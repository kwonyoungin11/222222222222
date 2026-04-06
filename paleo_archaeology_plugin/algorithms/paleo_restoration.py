from pathlib import Path

from qgis import processing
from qgis.core import (
    QgsProcessing,
    QgsProcessingAlgorithm,
    QgsProcessingException,
    QgsProcessingOutputVectorLayer,
    QgsProcessingParameterFolderDestination,
    QgsProcessingParameterRasterLayer,
    QgsProcessingParameterString,
    QgsProcessingParameterVectorLayer,
)


class PaleoRestorationAlgorithm(QgsProcessingAlgorithm):
    INPUT_DEM = "INPUT_DEM"
    INPUT_GEOLOGY = "INPUT_GEOLOGY"
    INPUT_SURVEY = "INPUT_SURVEY"
    GEOLOGY_FIELD = "GEOLOGY_FIELD"
    ALLUVIAL_CODE = "ALLUVIAL_CODE"
    OUTPUT_DIR = "OUTPUT_DIR"
    OUTPUT_GEOLOGY_CLIP = "OUTPUT_GEOLOGY_CLIP"
    OUTPUT_ALLUVIAL_ZONE = "OUTPUT_ALLUVIAL_ZONE"

    def createInstance(self):
        return PaleoRestorationAlgorithm()

    def name(self):
        return "paleo_restoration"

    def displayName(self):
        return "04. 고지형 복원 (충적층 식별)"

    def group(self):
        return "고지형분석"

    def groupId(self):
        return "paleo_analysis"

    def shortHelpString(self):
        return (
            "지질도에서 충적층을 식별해 조사구역 기준으로 클립합니다. "
            "Zwertvaegher et al. (2013), doi:10.1002/gea.21426 를 참고한 "
            "고지형 복원 보조 단계입니다."
        )

    def initAlgorithm(self, config=None):
        self.addParameter(
            QgsProcessingParameterRasterLayer(
                self.INPUT_DEM,
                "Input DEM",
            )
        )
        self.addParameter(
            QgsProcessingParameterVectorLayer(
                self.INPUT_GEOLOGY,
                "Input geology",
                [QgsProcessing.TypeVectorAnyGeometry],
                optional=True,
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
            QgsProcessingParameterString(
                self.GEOLOGY_FIELD,
                "Geology field",
                defaultValue="GEOLOGY",
            )
        )
        self.addParameter(
            QgsProcessingParameterString(
                self.ALLUVIAL_CODE,
                "Alluvial code",
                defaultValue="Qa,Qal,Qd",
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
                self.OUTPUT_GEOLOGY_CLIP,
                "Clipped geology",
            )
        )
        self.addOutput(
            QgsProcessingOutputVectorLayer(
                self.OUTPUT_ALLUVIAL_ZONE,
                "Alluvial zone",
            )
        )

    def processAlgorithm(self, parameters, context, feedback):
        dem_layer = self.parameterAsRasterLayer(parameters, self.INPUT_DEM, context)
        geology_layer = self.parameterAsVectorLayer(parameters, self.INPUT_GEOLOGY, context)
        survey_layer = self.parameterAsVectorLayer(parameters, self.INPUT_SURVEY, context)
        geology_field = self.parameterAsString(parameters, self.GEOLOGY_FIELD, context).strip() or "GEOLOGY"
        alluvial_code = self.parameterAsString(parameters, self.ALLUVIAL_CODE, context)
        output_dir = Path(self.parameterAsString(parameters, self.OUTPUT_DIR, context))

        if dem_layer is None:
            raise QgsProcessingException("A valid DEM raster layer is required.")

        if geology_layer is None:
            feedback.pushInfo("Input geology layer was not provided. Skipping paleo restoration outputs.")
            return {
                self.OUTPUT_GEOLOGY_CLIP: "",
                self.OUTPUT_ALLUVIAL_ZONE: "",
            }

        if survey_layer is None:
            raise QgsProcessingException("A valid survey vector layer is required.")

        output_dir.mkdir(parents=True, exist_ok=True)

        geology_clip_path = str(output_dir / "geology_clip.shp")
        alluvial_zone_path = str(output_dir / "alluvial_zone.shp")

        feedback.pushInfo("Clipping geology layer by survey extent")
        geology_clip = processing.run(
            "native:clip",
            {
                "INPUT": geology_layer,
                "OVERLAY": survey_layer,
                "OUTPUT": geology_clip_path,
            },
            context=context,
            feedback=feedback,
            is_child_algorithm=True,
        )["OUTPUT"]

        codes = [code.strip() for code in alluvial_code.split(",") if code.strip()]
        if not codes:
            raise QgsProcessingException("At least one alluvial code is required.")

        expression = " OR ".join(
            f'"{self._escape_field_name(geology_field)}" = \'{self._escape_value(code)}\''
            for code in codes
        )

        feedback.pushInfo("Extracting alluvial geology polygons")
        alluvial_zone = processing.run(
            "native:extractbyexpression",
            {
                "INPUT": geology_clip,
                "EXPRESSION": expression,
                "OUTPUT": alluvial_zone_path,
            },
            context=context,
            feedback=feedback,
            is_child_algorithm=True,
        )["OUTPUT"]

        return {
            self.OUTPUT_GEOLOGY_CLIP: geology_clip,
            self.OUTPUT_ALLUVIAL_ZONE: alluvial_zone,
        }

    def _escape_field_name(self, value):
        return value.replace('"', '""')

    def _escape_value(self, value):
        return value.replace("'", "''")
