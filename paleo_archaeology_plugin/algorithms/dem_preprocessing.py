from pathlib import Path

from qgis import processing
from qgis.core import (
    QgsCoordinateReferenceSystem,
    QgsProcessing,
    QgsProcessingAlgorithm,
    QgsProcessingException,
    QgsProcessingOutputRasterLayer,
    QgsProcessingOutputVectorLayer,
    QgsProcessingParameterFolderDestination,
    QgsProcessingParameterNumber,
    QgsProcessingParameterRasterLayer,
    QgsProcessingParameterVectorLayer,
)


class DemPreprocessingAlgorithm(QgsProcessingAlgorithm):
    INPUT_DEM = "INPUT_DEM"
    INPUT_SURVEY = "INPUT_SURVEY"
    BUFFER_DISTANCE = "BUFFER_DISTANCE"
    OUTPUT_DIR = "OUTPUT_DIR"
    OUTPUT_DEM_CLIP = "OUTPUT_DEM_CLIP"
    OUTPUT_SURVEY_BUFFERED = "OUTPUT_SURVEY_BUFFERED"

    def createInstance(self):
        return DemPreprocessingAlgorithm()

    def name(self):
        return "dem_preprocessing"

    def displayName(self):
        return "01. DEM 전처리"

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
            QgsProcessingParameterVectorLayer(
                self.INPUT_SURVEY,
                "Input survey",
                [QgsProcessing.TypeVectorAnyGeometry],
            )
        )
        self.addParameter(
            QgsProcessingParameterNumber(
                self.BUFFER_DISTANCE,
                "Buffer distance",
                QgsProcessingParameterNumber.Integer,
                defaultValue=500,
                minValue=0,
            )
        )
        self.addParameter(
            QgsProcessingParameterFolderDestination(
                self.OUTPUT_DIR,
                "Output directory",
            )
        )

        self.addOutput(
            QgsProcessingOutputRasterLayer(
                self.OUTPUT_DEM_CLIP,
                "Clipped DEM",
            )
        )
        self.addOutput(
            QgsProcessingOutputVectorLayer(
                self.OUTPUT_SURVEY_BUFFERED,
                "Buffered survey",
            )
        )

    def processAlgorithm(self, parameters, context, feedback):
        dem_layer = self.parameterAsRasterLayer(parameters, self.INPUT_DEM, context)
        survey_layer = self.parameterAsVectorLayer(parameters, self.INPUT_SURVEY, context)
        buffer_distance = self.parameterAsInt(parameters, self.BUFFER_DISTANCE, context)
        output_dir = Path(self.parameterAsString(parameters, self.OUTPUT_DIR, context))

        if dem_layer is None:
            raise QgsProcessingException("A valid DEM raster layer is required.")

        if survey_layer is None:
            raise QgsProcessingException("A valid survey vector layer is required.")

        output_dir.mkdir(parents=True, exist_ok=True)

        target_crs = QgsCoordinateReferenceSystem("EPSG:5186")
        survey_reprojected_path = str(output_dir / "survey_5186.gpkg")
        survey_buffered_path = str(output_dir / "survey_buffered_5186.gpkg")
        dem_reprojected_path = str(output_dir / "dem_5186.tif")
        dem_clipped_path = str(output_dir / "dem_clipped_5186.tif")

        feedback.pushInfo("Reprojecting survey to EPSG:5186")
        survey_reprojected = processing.run(
            "native:reprojectlayer",
            {
                "INPUT": survey_layer,
                "TARGET_CRS": target_crs,
                "OUTPUT": survey_reprojected_path,
            },
            context=context,
            feedback=feedback,
            is_child_algorithm=True,
        )["OUTPUT"]

        feedback.pushInfo("Buffering survey geometry")
        survey_buffered = processing.run(
            "native:buffer",
            {
                "INPUT": survey_reprojected,
                "DISTANCE": buffer_distance,
                "SEGMENTS": 5,
                "DISSOLVE": True,
                "END_CAP_STYLE": 0,
                "JOIN_STYLE": 0,
                "MITER_LIMIT": 2,
                "OUTPUT": survey_buffered_path,
            },
            context=context,
            feedback=feedback,
            is_child_algorithm=True,
        )["OUTPUT"]

        dem_input = dem_layer
        if dem_layer.crs().authid() != target_crs.authid():
            feedback.pushInfo("Reprojecting DEM to EPSG:5186")
            dem_input = processing.run(
                "gdal:warpreproject",
                {
                    "INPUT": dem_layer,
                    "TARGET_CRS": target_crs,
                    "NODATA": -9999,
                    "OUTPUT": dem_reprojected_path,
                },
                context=context,
                feedback=feedback,
                is_child_algorithm=True,
            )["OUTPUT"]

        feedback.pushInfo("Clipping DEM with buffered survey")
        dem_clipped = processing.run(
            "gdal:cliprasterbymasklayer",
            {
                "INPUT": dem_input,
                "MASK": survey_buffered,
                "NODATA": -9999,
                "CROP_TO_CUTLINE": True,
                "KEEP_RESOLUTION": True,
                "OUTPUT": dem_clipped_path,
            },
            context=context,
            feedback=feedback,
            is_child_algorithm=True,
        )["OUTPUT"]

        return {
            self.OUTPUT_DEM_CLIP: dem_clipped,
            self.OUTPUT_SURVEY_BUFFERED: survey_buffered,
        }
