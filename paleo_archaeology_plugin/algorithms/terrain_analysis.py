from __future__ import annotations

from pathlib import Path

import numpy as np
from osgeo import gdal
from qgis import processing
from qgis.core import (
    QgsProcessingAlgorithm,
    QgsProcessingException,
    QgsProcessingOutputRasterLayer,
    QgsProcessingOutputVectorLayer,
    QgsProcessingParameterFolderDestination,
    QgsProcessingParameterNumber,
    QgsProcessingParameterRasterLayer,
)


class TerrainAnalysisAlgorithm(QgsProcessingAlgorithm):
    INPUT_DEM = "INPUT_DEM"
    TPI_RADIUS = "TPI_RADIUS"
    CONTOUR_INTERVAL = "CONTOUR_INTERVAL"
    OUTPUT_DIR = "OUTPUT_DIR"

    OUTPUT_SLOPE = "OUTPUT_SLOPE"
    OUTPUT_ASPECT = "OUTPUT_ASPECT"
    OUTPUT_HILLSHADE = "OUTPUT_HILLSHADE"
    OUTPUT_TPI = "OUTPUT_TPI"
    OUTPUT_CONTOUR = "OUTPUT_CONTOUR"

    def createInstance(self):
        return TerrainAnalysisAlgorithm()

    def name(self):
        return "terrain_analysis"

    def displayName(self):
        return "02. 지형 분석"

    def group(self):
        return "고지형분석"

    def groupId(self):
        return "paleo_analysis"

    def initAlgorithm(self, config=None):
        self.addParameter(
            QgsProcessingParameterRasterLayer(
                self.INPUT_DEM,
                "Input DEM",
            )
        )
        self.addParameter(
            QgsProcessingParameterNumber(
                self.TPI_RADIUS,
                "TPI radius (cells)",
                QgsProcessingParameterNumber.Integer,
                defaultValue=25,
                minValue=1,
            )
        )
        self.addParameter(
            QgsProcessingParameterNumber(
                self.CONTOUR_INTERVAL,
                "Contour interval",
                QgsProcessingParameterNumber.Integer,
                defaultValue=5,
                minValue=1,
            )
        )
        self.addParameter(
            QgsProcessingParameterFolderDestination(
                self.OUTPUT_DIR,
                "Output directory",
            )
        )

        self.addOutput(QgsProcessingOutputRasterLayer(self.OUTPUT_SLOPE, "Slope"))
        self.addOutput(QgsProcessingOutputRasterLayer(self.OUTPUT_ASPECT, "Aspect"))
        self.addOutput(QgsProcessingOutputRasterLayer(self.OUTPUT_HILLSHADE, "Hillshade"))
        self.addOutput(QgsProcessingOutputRasterLayer(self.OUTPUT_TPI, "TPI"))
        self.addOutput(QgsProcessingOutputVectorLayer(self.OUTPUT_CONTOUR, "Contour"))

    def processAlgorithm(self, parameters, context, feedback):
        dem_layer = self.parameterAsRasterLayer(parameters, self.INPUT_DEM, context)
        tpi_radius = self.parameterAsInt(parameters, self.TPI_RADIUS, context)
        contour_interval = self.parameterAsInt(parameters, self.CONTOUR_INTERVAL, context)
        output_dir = Path(self.parameterAsString(parameters, self.OUTPUT_DIR, context))

        if dem_layer is None:
            raise QgsProcessingException("A valid DEM raster layer is required.")

        output_dir.mkdir(parents=True, exist_ok=True)

        slope_path = str(output_dir / "slope.tif")
        aspect_path = str(output_dir / "aspect.tif")
        hillshade_path = str(output_dir / "hillshade.tif")
        contour_path = str(output_dir / "contour.shp")
        tpi_path = str(output_dir / "tpi.tif")

        feedback.pushInfo("Calculating slope raster")
        slope_output = processing.run(
            "gdal:slope",
            {
                "INPUT": dem_layer,
                "BAND": 1,
                "SCALE": 1.0,
                "AS_PERCENT": False,
                "COMPUTE_EDGES": False,
                "ZEVENBERGEN": False,
                "OUTPUT": slope_path,
            },
            context=context,
            feedback=feedback,
            is_child_algorithm=True,
        )["OUTPUT"]

        feedback.pushInfo("Calculating aspect raster")
        aspect_output = processing.run(
            "gdal:aspect",
            {
                "INPUT": dem_layer,
                "BAND": 1,
                "TRIG_ANGLE": False,
                "ZERO_FLAT": False,
                "COMPUTE_EDGES": True,
                "ZEVENBERGEN": False,
                "OUTPUT": aspect_path,
            },
            context=context,
            feedback=feedback,
            is_child_algorithm=True,
        )["OUTPUT"]

        feedback.pushInfo("Calculating hillshade raster")
        hillshade_output = processing.run(
            "gdal:hillshade",
            {
                "INPUT": dem_layer,
                "BAND": 1,
                "Z_FACTOR": 1.5,
                "SCALE": 1.0,
                "AZIMUTH": 315.0,
                "ALTITUDE": 45.0,
                "COMPUTE_EDGES": False,
                "ZEVENBERGEN": False,
                "COMBINED": False,
                "MULTIDIRECTIONAL": False,
                "OUTPUT": hillshade_path,
            },
            context=context,
            feedback=feedback,
            is_child_algorithm=True,
        )["OUTPUT"]

        feedback.pushInfo("Extracting contours")
        contour_output = processing.run(
            "gdal:contour",
            {
                "INPUT": dem_layer,
                "BAND": 1,
                "INTERVAL": contour_interval,
                "FIELD_NAME": "ELEV",
                "CREATE_3D": False,
                "IGNORE_NODATA": False,
                "OUTPUT": contour_path,
            },
            context=context,
            feedback=feedback,
            is_child_algorithm=True,
        )["OUTPUT"]

        feedback.pushInfo(f"Computing normalized TPI with radius {tpi_radius}")
        tpi_output = self._create_tpi_raster(
            dem_path=dem_layer.source(),
            radius=tpi_radius,
            output_path=tpi_path,
            feedback=feedback,
        )
        if tpi_output is None:
            return {}

        return {
            self.OUTPUT_SLOPE: slope_output,
            self.OUTPUT_ASPECT: aspect_output,
            self.OUTPUT_HILLSHADE: hillshade_output,
            self.OUTPUT_TPI: tpi_output,
            self.OUTPUT_CONTOUR: contour_output,
        }

    def _create_tpi_raster(
        self,
        dem_path: str,
        radius: int,
        output_path: str,
        feedback,
    ) -> str | None:
        gdal.UseExceptions()

        dem_dataset = gdal.Open(dem_path)
        if dem_dataset is None:
            raise QgsProcessingException(f"Could not open DEM with GDAL: {dem_path}")

        band = dem_dataset.GetRasterBand(1)
        if band is None:
            dem_dataset = None
            raise QgsProcessingException(f"DEM does not contain band 1: {dem_path}")

        dem_array = band.ReadAsArray().astype(np.float32, copy=False)
        nodata_value = band.GetNoDataValue()

        working_array = dem_array.astype(np.float64, copy=True)
        if nodata_value is not None:
            if np.isnan(nodata_value):
                working_array[np.isnan(working_array)] = np.nan
            else:
                working_array[working_array == nodata_value] = np.nan

        tpi_array = self._compute_normalized_tpi(working_array, radius, feedback)
        if tpi_array is None:
            dem_dataset = None
            return None

        driver = gdal.GetDriverByName("GTiff")
        if driver is None:
            dem_dataset = None
            raise QgsProcessingException("GDAL GTiff driver is not available.")

        output_dataset = driver.Create(
            output_path,
            dem_dataset.RasterXSize,
            dem_dataset.RasterYSize,
            1,
            gdal.GDT_Float32,
        )
        if output_dataset is None:
            raise QgsProcessingException(f"Could not create output raster: {output_path}")

        output_dataset.SetGeoTransform(dem_dataset.GetGeoTransform())
        output_dataset.SetProjection(dem_dataset.GetProjection())

        output_band = output_dataset.GetRasterBand(1)
        output_band.WriteArray(tpi_array.astype(np.float32))
        output_band.SetDescription("TPI")
        output_band.SetNoDataValue(-9999.0)
        output_band.FlushCache()

        output_dataset.FlushCache()
        output_dataset = None
        dem_dataset = None
        return output_path

    def _compute_normalized_tpi(self, dem_array: np.ndarray, radius: int, feedback) -> np.ndarray | None:
        window_size = (radius * 2) + 1
        padded = np.pad(dem_array, pad_width=radius, mode="edge")
        windows = np.lib.stride_tricks.sliding_window_view(padded, (window_size, window_size))

        focal_mean = np.full(dem_array.shape, np.nan, dtype=np.float64)
        row_count = dem_array.shape[0]

        for row in range(row_count):
            if feedback.isCanceled():
                feedback.pushInfo("TPI calculation canceled.")
                return None

            row_windows = windows[row]
            sums = np.nansum(row_windows, axis=(-2, -1))
            valid_counts = np.sum(np.isfinite(row_windows), axis=(-2, -1))
            focal_mean[row] = np.divide(
                sums,
                valid_counts,
                out=np.full(sums.shape, np.nan, dtype=np.float64),
                where=valid_counts > 0,
            )
            feedback.setProgress(80 + int(((row + 1) / row_count) * 20))

        tpi = dem_array - focal_mean
        normalized_tpi = np.full(tpi.shape, -9999.0, dtype=np.float32)
        valid_mask = np.isfinite(tpi)

        if not np.any(valid_mask):
            return normalized_tpi

        std_dev = float(np.std(tpi[valid_mask]))
        if std_dev > 0:
            normalized_tpi[valid_mask] = (tpi[valid_mask] / std_dev).astype(np.float32)
        else:
            normalized_tpi[valid_mask] = 0.0

        return normalized_tpi
