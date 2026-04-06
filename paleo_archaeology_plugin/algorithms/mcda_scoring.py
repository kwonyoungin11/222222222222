from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from osgeo import gdal
from qgis import processing
from qgis.core import (
    QgsProcessing,
    QgsProcessingAlgorithm,
    QgsProcessingException,
    QgsProcessingOutputRasterLayer,
    QgsProcessingOutputVectorLayer,
    QgsProcessingParameterFile,
    QgsProcessingParameterFolderDestination,
    QgsProcessingParameterRasterLayer,
    QgsProcessingParameterVectorLayer,
)

from ..core.scoring import (
    compute_composite,
    score_aspect,
    score_elevation,
    score_slope,
    score_tpi,
    score_water_distance,
)

gdal.UseExceptions()


DEFAULT_WEIGHTS = {
    "slope": 0.30,
    "tpi": 0.25,
    "water_distance": 0.20,
    "aspect": 0.15,
    "elevation": 0.10,
}


def _extract_weights(payload: dict) -> dict[str, float]:
    weights = DEFAULT_WEIGHTS.copy()
    variables = payload.get("variables", {})
    if not isinstance(variables, dict):
        return weights

    for key in DEFAULT_WEIGHTS:
        value = variables.get(key)
        if isinstance(value, dict) and "weight" in value:
            weights[key] = float(value["weight"])

    return weights


def _load_weights(weights_path: str | None) -> dict[str, float]:
    if not weights_path:
        return DEFAULT_WEIGHTS.copy()

    path = Path(weights_path)
    if not path.exists():
        raise QgsProcessingException(f"Weights file does not exist: {weights_path}")

    with path.open("r", encoding="utf-8") as stream:
        payload = json.load(stream)

    return _extract_weights(payload)


def _load_array(path: str) -> np.ndarray:
    dataset = gdal.Open(path)
    if dataset is None:
        raise QgsProcessingException(f"Could not open raster with GDAL: {path}")

    band = dataset.GetRasterBand(1)
    if band is None:
        dataset = None
        raise QgsProcessingException(f"Raster does not contain band 1: {path}")

    array = band.ReadAsArray().astype(np.float64, copy=False)
    nodata_value = band.GetNoDataValue()

    if nodata_value is not None:
        if np.isnan(nodata_value):
            array[np.isnan(array)] = np.nan
        else:
            array[array == nodata_value] = np.nan

    array[~np.isfinite(array)] = np.nan
    dataset = None
    return array


def _reallocate_water_weight(weights: dict[str, float]) -> dict[str, float]:
    adjusted = weights.copy()
    adjusted["elevation"] = adjusted.get("elevation", 0.0) + adjusted.get("water_distance", 0.0)
    adjusted.pop("water_distance", None)
    return adjusted


def _classify_scores(composite: np.ndarray) -> np.ndarray:
    return np.where(
        np.isnan(composite),
        0,
        np.where(
            composite >= 75,
            1,
            np.where(composite >= 55, 2, np.where(composite >= 35, 3, 4)),
        ),
    ).astype(np.uint8)


def _grade_counts(composite: np.ndarray) -> dict[int, int]:
    valid = composite[~np.isnan(composite)]
    if valid.size == 0:
        return {1: 0, 2: 0, 3: 0, 4: 0}

    return {
        1: int(np.sum(valid >= 75)),
        2: int(np.sum((valid >= 55) & (valid < 75))),
        3: int(np.sum((valid >= 35) & (valid < 55))),
        4: int(np.sum(valid < 35)),
    }


def _validate_shapes(reference_shape: tuple[int, int], arrays: dict[str, np.ndarray]) -> None:
    for name, array in arrays.items():
        if array.shape != reference_shape:
            raise QgsProcessingException(
                f"Raster shape mismatch for {name}: expected {reference_shape}, got {array.shape}"
            )


def _write_raster(
    output_path: str,
    reference_path: str,
    array: np.ndarray,
    *,
    gdal_type: int,
    nodata_value: float | int,
    description: str,
) -> str:
    reference_dataset = gdal.Open(reference_path)
    if reference_dataset is None:
        raise QgsProcessingException(f"Could not open reference raster with GDAL: {reference_path}")

    driver = gdal.GetDriverByName("GTiff")
    if driver is None:
        reference_dataset = None
        raise QgsProcessingException("GDAL GTiff driver is not available.")

    output_dataset = driver.Create(
        output_path,
        reference_dataset.RasterXSize,
        reference_dataset.RasterYSize,
        1,
        gdal_type,
    )
    if output_dataset is None:
        reference_dataset = None
        raise QgsProcessingException(f"Could not create output raster: {output_path}")

    output_dataset.SetGeoTransform(reference_dataset.GetGeoTransform())
    output_dataset.SetProjection(reference_dataset.GetProjection())

    output_band = output_dataset.GetRasterBand(1)
    output_band.SetNoDataValue(nodata_value)
    output_band.SetDescription(description)

    if gdal_type == gdal.GDT_Byte:
        output_band.WriteArray(array.astype(np.uint8))
    else:
        output_band.WriteArray(np.where(np.isnan(array), nodata_value, array).astype(np.float32))

    output_band.FlushCache()
    output_dataset.FlushCache()

    output_dataset = None
    reference_dataset = None
    return output_path


class McdaScoringAlgorithm(QgsProcessingAlgorithm):
    INPUT_SLOPE = "INPUT_SLOPE"
    INPUT_ASPECT = "INPUT_ASPECT"
    INPUT_TPI = "INPUT_TPI"
    INPUT_DEM = "INPUT_DEM"
    INPUT_WATER_DIST = "INPUT_WATER_DIST"
    INPUT_NEARBY_SITES = "INPUT_NEARBY_SITES"
    WEIGHTS_FILE = "WEIGHTS_FILE"
    OUTPUT_DIR = "OUTPUT_DIR"

    OUTPUT_SCORE = "OUTPUT_SCORE"
    OUTPUT_ZONES = "OUTPUT_ZONES"

    def createInstance(self):
        return McdaScoringAlgorithm()

    def name(self):
        return "mcda_scoring"

    def displayName(self):
        return "06. MCDA 점수화"

    def group(self):
        return "고지형분석"

    def groupId(self):
        return "paleo_analysis"

    def shortHelpString(self):
        return (
            "다기준의사결정분석(MCDA) 기반 유적 형성 가능성 점수를 계산합니다. "
            "기본 가중치는 Vogel 2016, Schneider 2017, Gyucha 2011, Legg 2010을 반영합니다."
        )

    def initAlgorithm(self, config=None):
        self.addParameter(QgsProcessingParameterRasterLayer(self.INPUT_SLOPE, "Slope raster"))
        self.addParameter(QgsProcessingParameterRasterLayer(self.INPUT_ASPECT, "Aspect raster"))
        self.addParameter(QgsProcessingParameterRasterLayer(self.INPUT_TPI, "TPI raster"))
        self.addParameter(QgsProcessingParameterRasterLayer(self.INPUT_DEM, "DEM raster"))
        self.addParameter(
            QgsProcessingParameterRasterLayer(
                self.INPUT_WATER_DIST,
                "Water distance raster",
                optional=True,
            )
        )
        self.addParameter(
            QgsProcessingParameterVectorLayer(
                self.INPUT_NEARBY_SITES,
                "Nearby sites vector",
                [QgsProcessing.TypeVectorAnyGeometry],
                optional=True,
            )
        )
        self.addParameter(
            QgsProcessingParameterFile(
                self.WEIGHTS_FILE,
                "Weights JSON file",
                extension="json",
                optional=True,
            )
        )
        self.addParameter(QgsProcessingParameterFolderDestination(self.OUTPUT_DIR, "Output directory"))

        self.addOutput(QgsProcessingOutputRasterLayer(self.OUTPUT_SCORE, "Archaeological score raster"))
        self.addOutput(QgsProcessingOutputVectorLayer(self.OUTPUT_ZONES, "Potential zones"))

    def processAlgorithm(self, parameters, context, feedback):
        slope_layer = self.parameterAsRasterLayer(parameters, self.INPUT_SLOPE, context)
        aspect_layer = self.parameterAsRasterLayer(parameters, self.INPUT_ASPECT, context)
        tpi_layer = self.parameterAsRasterLayer(parameters, self.INPUT_TPI, context)
        dem_layer = self.parameterAsRasterLayer(parameters, self.INPUT_DEM, context)
        water_layer = self.parameterAsRasterLayer(parameters, self.INPUT_WATER_DIST, context)
        self.parameterAsVectorLayer(parameters, self.INPUT_NEARBY_SITES, context)
        weights_path = self.parameterAsString(parameters, self.WEIGHTS_FILE, context)
        output_dir = Path(self.parameterAsString(parameters, self.OUTPUT_DIR, context))

        if slope_layer is None:
            raise QgsProcessingException("A valid slope raster layer is required.")
        if aspect_layer is None:
            raise QgsProcessingException("A valid aspect raster layer is required.")
        if tpi_layer is None:
            raise QgsProcessingException("A valid TPI raster layer is required.")
        if dem_layer is None:
            raise QgsProcessingException("A valid DEM raster layer is required.")

        output_dir.mkdir(parents=True, exist_ok=True)

        feedback.pushInfo("Loading MCDA weights")
        weights = _load_weights(weights_path)

        if feedback.isCanceled():
            return {}

        feedback.pushInfo("Loading and scoring raster inputs")
        slope_array = _load_array(slope_layer.source())
        aspect_array = _load_array(aspect_layer.source())
        tpi_array = _load_array(tpi_layer.source())
        dem_array = _load_array(dem_layer.source())

        _validate_shapes(
            dem_array.shape,
            {
                "slope": slope_array,
                "aspect": aspect_array,
                "tpi": tpi_array,
            },
        )

        layers = {
            "slope": score_slope(slope_array),
            "tpi": score_tpi(tpi_array),
            "aspect": score_aspect(aspect_array),
            "elevation": score_elevation(dem_array),
        }

        if water_layer is not None:
            water_array = _load_array(water_layer.source())
            _validate_shapes(dem_array.shape, {"water_distance": water_array})
            layers["water_distance"] = score_water_distance(water_array)
        else:
            weights = _reallocate_water_weight(weights)
            feedback.pushInfo("Water distance raster not provided. Reassigned its weight to elevation.")

        feedback.setProgress(40)
        if feedback.isCanceled():
            return {}

        composite = compute_composite(layers, weights)

        feedback.pushInfo("Saving archaeological score raster")
        score_path = _write_raster(
            str(output_dir / "archaeological_score.tif"),
            dem_layer.source(),
            composite,
            gdal_type=gdal.GDT_Float32,
            nodata_value=-9999.0,
            description="Archaeological score",
        )

        feedback.setProgress(70)
        if feedback.isCanceled():
            return {}

        feedback.pushInfo("Creating classification raster")
        class_array = _classify_scores(composite)
        class_path = _write_raster(
            str(output_dir / "archaeological_grade.tif"),
            dem_layer.source(),
            class_array,
            gdal_type=gdal.GDT_Byte,
            nodata_value=0,
            description="Archaeological grade",
        )

        feedback.pushInfo("Polygonizing classified zones")
        zones_path = str(output_dir / "potential_zones.shp")
        polygonized = processing.run(
            "gdal:polygonize",
            {
                "INPUT": class_path,
                "BAND": 1,
                "FIELD": "grade",
                "OUTPUT": zones_path,
            },
            context=context,
            feedback=feedback,
            is_child_algorithm=True,
        )["OUTPUT"]

        feedback.setProgress(90)
        self._log_grade_statistics(composite, feedback)
        feedback.setProgress(100)

        return {
            self.OUTPUT_SCORE: score_path,
            self.OUTPUT_ZONES: polygonized,
        }

    def _log_grade_statistics(self, composite: np.ndarray, feedback) -> None:
        counts = _grade_counts(composite)
        feedback.pushInfo(f"Grade 1 (>=75): {counts[1]:,} cells")
        feedback.pushInfo(f"Grade 2 (>=55): {counts[2]:,} cells")
        feedback.pushInfo(f"Grade 3 (>=35): {counts[3]:,} cells")
        feedback.pushInfo(f"Grade 4 (<35): {counts[4]:,} cells")
