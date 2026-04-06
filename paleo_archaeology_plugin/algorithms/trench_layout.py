from __future__ import annotations

from pathlib import Path

import numpy as np
from osgeo import gdal, ogr
from qgis.core import (
    QgsProcessingAlgorithm,
    QgsProcessingException,
    QgsProcessingOutputVectorLayer,
    QgsProcessingParameterFolderDestination,
    QgsProcessingParameterNumber,
    QgsProcessingParameterRasterLayer,
    QgsProcessingParameterVectorLayer,
)

from ..core.trench import find_key_terrain_points, generate_grid_trenches

gdal.UseExceptions()


def _load_raster_array(path: str) -> tuple[object, np.ndarray]:
    dataset = gdal.Open(path)
    if dataset is None:
        raise QgsProcessingException(f"Could not open raster with GDAL: {path}")

    band = dataset.GetRasterBand(1)
    if band is None:
        dataset = None
        raise QgsProcessingException(f"Raster does not contain band 1: {path}")

    array = band.ReadAsArray().astype(np.float64, copy=True)
    nodata_value = band.GetNoDataValue()

    if nodata_value is not None:
        if np.isnan(nodata_value):
            array[np.isnan(array)] = np.nan
        else:
            array[array == nodata_value] = np.nan

    array[~np.isfinite(array)] = np.nan
    return dataset, array


def _build_polygon(ring_coords: list[tuple[float, float]]) -> object:
    ring = ogr.Geometry(ogr.wkbLinearRing)
    for x_coord, y_coord in ring_coords:
        ring.AddPoint(float(x_coord), float(y_coord))

    polygon = ogr.Geometry(ogr.wkbPolygon)
    polygon.AddGeometry(ring)
    return polygon


def _create_output_layer(output_path: Path, srs) -> tuple[object, object]:
    driver = ogr.GetDriverByName("ESRI Shapefile")
    if driver is None:
        raise QgsProcessingException("OGR ESRI Shapefile driver is not available.")

    output_path_str = str(output_path)
    if output_path.exists():
        driver.DeleteDataSource(output_path_str)

    dataset = driver.CreateDataSource(output_path_str)
    if dataset is None:
        raise QgsProcessingException(f"Could not create output shapefile: {output_path_str}")

    layer = dataset.CreateLayer("trench_layout", srs=srs, geom_type=ogr.wkbPolygon)
    if layer is None:
        dataset = None
        raise QgsProcessingException(f"Could not create output layer: {output_path_str}")

    field_type = ogr.FieldDefn("type", ogr.OFTString)
    field_type.SetWidth(32)
    layer.CreateField(field_type)

    field_reason = ogr.FieldDefn("reason", ogr.OFTString)
    field_reason.SetWidth(120)
    layer.CreateField(field_reason)

    layer.CreateField(ogr.FieldDefn("grade", ogr.OFTInteger))
    return dataset, layer


def _write_feature(output_layer, geometry, trench_type: str, reason: str, grade: int) -> None:
    feature = ogr.Feature(output_layer.GetLayerDefn())
    feature.SetGeometry(geometry)
    feature.SetField("type", trench_type)
    feature.SetField("reason", reason)
    feature.SetField("grade", int(grade))
    output_layer.CreateFeature(feature)
    feature = None


class TrenchLayoutAlgorithm(QgsProcessingAlgorithm):
    INPUT_ZONES = "INPUT_ZONES"
    INPUT_TPI = "INPUT_TPI"
    INPUT_SLOPE = "INPUT_SLOPE"
    GRADE1_SPACING = "GRADE1_SPACING"
    GRADE2_SPACING = "GRADE2_SPACING"
    TRENCH_WIDTH = "TRENCH_WIDTH"
    TRENCH_LENGTH = "TRENCH_LENGTH"
    OUTPUT_DIR = "OUTPUT_DIR"

    OUTPUT_TRENCH = "OUTPUT_TRENCH"

    def createInstance(self):
        return TrenchLayoutAlgorithm()

    def name(self):
        return "trench_layout"

    def displayName(self):
        return "08. 트렌치 배치"

    def group(self):
        return "고지형분석"

    def groupId(self):
        return "paleo_analysis"

    def shortHelpString(self):
        return "고가능성 구역에 격자형 및 핵심 지점 트렌치를 배치합니다."

    def initAlgorithm(self, config=None):
        self.addParameter(QgsProcessingParameterVectorLayer(self.INPUT_ZONES, "Potential zones"))
        self.addParameter(QgsProcessingParameterRasterLayer(self.INPUT_TPI, "TPI raster"))
        self.addParameter(QgsProcessingParameterRasterLayer(self.INPUT_SLOPE, "Slope raster"))
        self.addParameter(
            QgsProcessingParameterNumber(
                self.GRADE1_SPACING,
                "Grade 1 trench spacing",
                QgsProcessingParameterNumber.Integer,
                defaultValue=20,
                minValue=1,
            )
        )
        self.addParameter(
            QgsProcessingParameterNumber(
                self.GRADE2_SPACING,
                "Grade 2 trench spacing",
                QgsProcessingParameterNumber.Integer,
                defaultValue=40,
                minValue=1,
            )
        )
        self.addParameter(
            QgsProcessingParameterNumber(
                self.TRENCH_WIDTH,
                "Trench width",
                QgsProcessingParameterNumber.Integer,
                defaultValue=5,
                minValue=1,
            )
        )
        self.addParameter(
            QgsProcessingParameterNumber(
                self.TRENCH_LENGTH,
                "Trench length",
                QgsProcessingParameterNumber.Integer,
                defaultValue=20,
                minValue=1,
            )
        )
        self.addParameter(QgsProcessingParameterFolderDestination(self.OUTPUT_DIR, "Output directory"))

        self.addOutput(QgsProcessingOutputVectorLayer(self.OUTPUT_TRENCH, "Trench layout"))

    def processAlgorithm(self, parameters, context, feedback):
        zones_layer = self.parameterAsVectorLayer(parameters, self.INPUT_ZONES, context)
        tpi_layer = self.parameterAsRasterLayer(parameters, self.INPUT_TPI, context)
        slope_layer = self.parameterAsRasterLayer(parameters, self.INPUT_SLOPE, context)
        grade1_spacing = self.parameterAsInt(parameters, self.GRADE1_SPACING, context)
        grade2_spacing = self.parameterAsInt(parameters, self.GRADE2_SPACING, context)
        trench_width = self.parameterAsInt(parameters, self.TRENCH_WIDTH, context)
        trench_length = self.parameterAsInt(parameters, self.TRENCH_LENGTH, context)
        output_dir = Path(self.parameterAsString(parameters, self.OUTPUT_DIR, context))

        if zones_layer is None:
            raise QgsProcessingException("A valid zones vector layer is required.")
        if tpi_layer is None:
            raise QgsProcessingException("A valid TPI raster layer is required.")
        if slope_layer is None:
            raise QgsProcessingException("A valid slope raster layer is required.")

        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / "trench_layout.shp"

        zones_dataset = None
        output_dataset = None
        tpi_dataset = None
        slope_dataset = None

        try:
            zones_dataset = ogr.Open(zones_layer.source())
            if zones_dataset is None:
                raise QgsProcessingException(f"Could not open zones with OGR: {zones_layer.source()}")

            zones_source = zones_dataset.GetLayer()
            if zones_source is None:
                raise QgsProcessingException(f"Could not access zone layer: {zones_layer.source()}")

            output_dataset, output_layer = _create_output_layer(output_path, zones_source.GetSpatialRef())

            trench_count = 0
            feedback.pushInfo("Placing grid trenches")
            for zone_feature in zones_source:
                if feedback.isCanceled():
                    break

                grade = zone_feature.GetField("grade")
                if grade not in (1, 2):
                    continue

                zone_geometry = zone_feature.GetGeometryRef()
                if zone_geometry is None or zone_geometry.IsEmpty():
                    continue

                zone_geometry = zone_geometry.Clone()
                envelope = zone_geometry.GetEnvelope()
                bbox = (envelope[0], envelope[2], envelope[1], envelope[3])
                spacing = grade1_spacing if grade == 1 else grade2_spacing

                for trench_ring in generate_grid_trenches(bbox, spacing, trench_width, trench_length):
                    trench_geometry = _build_polygon(trench_ring)
                    if not zone_geometry.Contains(trench_geometry):
                        trench_geometry = None
                        continue

                    _write_feature(
                        output_layer,
                        trench_geometry,
                        trench_type="grid",
                        reason=f"{spacing}m 간격 격자 배치",
                        grade=int(grade),
                    )
                    trench_geometry = None
                    trench_count += 1

            if feedback.isCanceled():
                return {self.OUTPUT_TRENCH: str(output_path)}

            feedback.setProgress(60)
            feedback.pushInfo("Placing key-point trenches")

            tpi_dataset, tpi_array = _load_raster_array(tpi_layer.source())
            slope_dataset, slope_array = _load_raster_array(slope_layer.source())

            reason_map = {
                "tpi_peak": "미고지 정상부 (TPI 극대)",
                "slope_break": "경사 변환점 (사면→평탄)",
            }
            key_points = find_key_terrain_points(
                tpi_array,
                slope_array,
                tpi_dataset.GetGeoTransform(),
            )

            for key_point in key_points:
                if feedback.isCanceled():
                    break

                x_coord = float(key_point["x"])
                y_coord = float(key_point["y"])
                trench_geometry = _build_polygon(
                    [
                        (x_coord - trench_width / 2.0, y_coord - trench_length / 2.0),
                        (x_coord + trench_width / 2.0, y_coord - trench_length / 2.0),
                        (x_coord + trench_width / 2.0, y_coord + trench_length / 2.0),
                        (x_coord - trench_width / 2.0, y_coord + trench_length / 2.0),
                        (x_coord - trench_width / 2.0, y_coord - trench_length / 2.0),
                    ]
                )

                _write_feature(
                    output_layer,
                    trench_geometry,
                    trench_type="key_point",
                    reason=reason_map.get(str(key_point["reason"]), str(key_point["reason"])),
                    grade=0,
                )
                trench_geometry = None
                trench_count += 1

            feedback.setProgress(100)
            feedback.pushInfo(f"Placed {trench_count} trenches")
            return {self.OUTPUT_TRENCH: str(output_path)}
        finally:
            tpi_dataset = None
            slope_dataset = None
            output_dataset = None
            zones_dataset = None
