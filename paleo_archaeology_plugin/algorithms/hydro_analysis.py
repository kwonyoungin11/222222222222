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
    QgsProcessingParameterRasterLayer,
)

gdal.UseExceptions()


class HydroAnalysisAlgorithm(QgsProcessingAlgorithm):
    INPUT_DEM = "INPUT_DEM"
    OUTPUT_DIR = "OUTPUT_DIR"
    OUTPUT_STREAM_NETWORK = "OUTPUT_STREAM_NETWORK"
    OUTPUT_WATER_DISTANCE = "OUTPUT_WATER_DISTANCE"

    def createInstance(self):
        return HydroAnalysisAlgorithm()

    def name(self):
        return "hydro_analysis"

    def displayName(self):
        return "03. 수계 분석"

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
            QgsProcessingParameterFolderDestination(
                self.OUTPUT_DIR,
                "Output directory",
            )
        )

        self.addOutput(
            QgsProcessingOutputVectorLayer(
                self.OUTPUT_STREAM_NETWORK,
                "Stream network",
            )
        )
        self.addOutput(
            QgsProcessingOutputRasterLayer(
                self.OUTPUT_WATER_DISTANCE,
                "Water distance raster",
            )
        )

    def processAlgorithm(self, parameters, context, feedback):
        dem_layer = self.parameterAsRasterLayer(parameters, self.INPUT_DEM, context)
        output_dir = Path(self.parameterAsString(parameters, self.OUTPUT_DIR, context))

        if dem_layer is None:
            raise QgsProcessingException("A valid DEM raster layer is required.")

        output_dir.mkdir(parents=True, exist_ok=True)

        flow_acc_path = str(output_dir / "flow_acc.tif")
        stream_rast_path = str(output_dir / "stream_rast.tif")
        water_distance_path = str(output_dir / "water_distance.tif")
        stream_network_path = str(output_dir / "stream_network.shp")

        feedback.pushInfo("Running SAGA flow accumulation")
        processing.run(
            "saga:flowaccumulationtopdown",
            {
                "ELEVATION": dem_layer,
                "FLOW": flow_acc_path,
                "METHOD": 0,
            },
            context=context,
            feedback=feedback,
            is_child_algorithm=True,
        )
        feedback.setProgress(25)

        if feedback.isCanceled():
            return {}

        feedback.pushInfo("Computing 95th percentile stream threshold")
        dem_ds = gdal.Open(dem_layer.source())
        flow_ds = gdal.Open(flow_acc_path)
        if dem_ds is None:
            raise QgsProcessingException("Failed to open the input DEM with GDAL.")
        if flow_ds is None:
            raise QgsProcessingException("Failed to open the flow accumulation raster with GDAL.")

        geo_transform = dem_ds.GetGeoTransform()
        projection = dem_ds.GetProjection()
        rows = dem_ds.RasterYSize
        cols = dem_ds.RasterXSize
        pixel_size = abs(geo_transform[1])

        flow_band = flow_ds.GetRasterBand(1)
        flow_arr = flow_band.ReadAsArray().astype(np.float32)
        flow_nodata = flow_band.GetNoDataValue()
        valid_mask = np.isfinite(flow_arr) & (flow_arr > 0)
        if flow_nodata is not None:
            valid_mask &= flow_arr != flow_nodata

        if not np.any(valid_mask):
            raise QgsProcessingException(
                "Flow accumulation raster does not contain positive values for thresholding."
            )

        threshold = float(np.percentile(flow_arr[valid_mask], 95))
        stream_arr = (flow_arr >= threshold).astype(np.uint8)

        driver = gdal.GetDriverByName("GTiff")
        stream_ds = driver.Create(stream_rast_path, cols, rows, 1, gdal.GDT_Byte)
        if stream_ds is None:
            raise QgsProcessingException("Failed to create the stream raster.")

        stream_ds.SetGeoTransform(geo_transform)
        stream_ds.SetProjection(projection)
        stream_band = stream_ds.GetRasterBand(1)
        stream_band.SetNoDataValue(0)
        stream_band.WriteArray(stream_arr)
        stream_band.FlushCache()
        stream_ds.FlushCache()
        stream_ds = None
        flow_ds = None
        feedback.setProgress(50)

        if feedback.isCanceled():
            dem_ds = None
            return {}

        feedback.pushInfo("Generating water distance raster")
        processing.run(
            "gdal:proximity",
            {
                "INPUT": stream_rast_path,
                "BAND": 1,
                "VALUES": "1",
                "UNITS": 0,
                "OUTPUT": water_distance_path,
            },
            context=context,
            feedback=feedback,
            is_child_algorithm=True,
        )
        feedback.setProgress(70)

        if feedback.isCanceled():
            dem_ds = None
            return {}

        feedback.pushInfo("Converting distance pixels to meters")
        distance_ds = gdal.Open(water_distance_path, gdal.GA_Update)
        if distance_ds is None:
            raise QgsProcessingException("Failed to open the water distance raster for update.")

        distance_band = distance_ds.GetRasterBand(1)
        distance_arr = distance_band.ReadAsArray().astype(np.float32)
        distance_nodata = distance_band.GetNoDataValue()
        if distance_nodata is None:
            distance_arr *= pixel_size
        else:
            valid_distance = distance_arr != distance_nodata
            distance_arr[valid_distance] *= pixel_size
        distance_band.WriteArray(distance_arr)
        distance_band.FlushCache()
        distance_ds.FlushCache()
        distance_ds = None
        feedback.setProgress(85)

        if feedback.isCanceled():
            dem_ds = None
            return {}

        feedback.pushInfo("Polygonizing stream raster")
        polygonized = processing.run(
            "gdal:polygonize",
            {
                "INPUT": stream_rast_path,
                "BAND": 1,
                "FIELD": "stream",
                "OUTPUT": stream_network_path,
            },
            context=context,
            feedback=feedback,
            is_child_algorithm=True,
        )["OUTPUT"]

        dem_ds = None
        feedback.setProgress(100)

        return {
            self.OUTPUT_STREAM_NETWORK: polygonized,
            self.OUTPUT_WATER_DISTANCE: water_distance_path,
        }
