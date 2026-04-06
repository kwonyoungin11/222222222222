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

        feedback.pushInfo("Computing flow accumulation (numpy D8)")
        dem_ds = gdal.Open(dem_layer.source())
        if dem_ds is None:
            raise QgsProcessingException("Failed to open DEM with GDAL.")
        dem_band = dem_ds.GetRasterBand(1)
        dem_arr = dem_band.ReadAsArray().astype(np.float64)
        dem_nodata = dem_band.GetNoDataValue()
        if dem_nodata is not None:
            dem_arr[dem_arr == dem_nodata] = np.nan

        rows_count, cols_count = dem_arr.shape
        flow_acc_arr = np.ones((rows_count, cols_count), dtype=np.float32)

        # D8 방향 (행 오프셋, 열 오프셋)
        neighbors = [(-1, -1), (-1, 0), (-1, 1),
                     (0, -1),           (0, 1),
                     (1, -1),  (1, 0),  (1, 1)]

        # 표고 내림차순 정렬
        flat = dem_arr.flatten()
        order = np.argsort(-np.nan_to_num(flat, nan=-9999))

        for idx in order:
            r, c = divmod(int(idx), cols_count)
            if np.isnan(dem_arr[r, c]):
                continue
            # 가장 낮은 이웃 찾기
            min_elev = dem_arr[r, c]
            min_r, min_c = -1, -1
            for dr, dc in neighbors:
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows_count and 0 <= nc < cols_count:
                    if not np.isnan(dem_arr[nr, nc]) and dem_arr[nr, nc] < min_elev:
                        min_elev = dem_arr[nr, nc]
                        min_r, min_c = nr, nc
            if min_r >= 0:
                flow_acc_arr[min_r, min_c] += flow_acc_arr[r, c]

        # 유량 축적 래스터 저장
        driver_fa = gdal.GetDriverByName("GTiff")
        fa_ds = driver_fa.Create(flow_acc_path, cols_count, rows_count, 1, gdal.GDT_Float32)
        fa_ds.SetGeoTransform(dem_ds.GetGeoTransform())
        fa_ds.SetProjection(dem_ds.GetProjection())
        fa_ds.GetRasterBand(1).WriteArray(flow_acc_arr)
        fa_ds.GetRasterBand(1).SetNoDataValue(-9999)
        fa_ds.FlushCache()
        fa_ds = None
        dem_ds = None
        feedback.pushInfo(f"Flow accumulation complete. Max: {np.nanmax(flow_acc_arr):.0f}")
        feedback.setProgress(25)

        if feedback.isCanceled():
            return {}

        feedback.pushInfo("Computing 95th percentile stream threshold")
        dem_ds = gdal.Open(dem_layer.source())
        flow_ds = gdal.Open(flow_acc_path)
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
