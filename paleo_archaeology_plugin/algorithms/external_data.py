from pathlib import Path

from qgis import processing
from qgis.core import (
    QgsProcessing,
    QgsProcessingAlgorithm,
    QgsProcessingException,
    QgsProcessingOutputVectorLayer,
    QgsProcessingParameterFolderDestination,
    QgsProcessingParameterNumber,
    QgsProcessingParameterVectorLayer,
)


class ExternalDataAlgorithm(QgsProcessingAlgorithm):
    INPUT_SURVEY = "INPUT_SURVEY"
    INPUT_SITES = "INPUT_SITES"
    INPUT_SOIL = "INPUT_SOIL"
    SEARCH_RADIUS = "SEARCH_RADIUS"
    OUTPUT_DIR = "OUTPUT_DIR"
    OUTPUT_NEARBY_SITES = "OUTPUT_NEARBY_SITES"
    OUTPUT_SOIL_CLIP = "OUTPUT_SOIL_CLIP"

    def createInstance(self):
        return ExternalDataAlgorithm()

    def name(self):
        return "external_data"

    def displayName(self):
        return "05. 외부 데이터 연계"

    def group(self):
        return "고지형분석"

    def groupId(self):
        return "paleo_analysis"

    def shortHelpString(self):
        return "조사구역 주변 유적과 토양도를 외부 데이터에서 추출합니다."

    def initAlgorithm(self, config=None):
        self.addParameter(
            QgsProcessingParameterVectorLayer(
                self.INPUT_SURVEY,
                "Input survey",
                [QgsProcessing.TypeVectorAnyGeometry],
            )
        )
        self.addParameter(
            QgsProcessingParameterVectorLayer(
                self.INPUT_SITES,
                "Input sites",
                [QgsProcessing.TypeVectorAnyGeometry],
                optional=True,
            )
        )
        self.addParameter(
            QgsProcessingParameterVectorLayer(
                self.INPUT_SOIL,
                "Input soil",
                [QgsProcessing.TypeVectorAnyGeometry],
                optional=True,
            )
        )
        self.addParameter(
            QgsProcessingParameterNumber(
                self.SEARCH_RADIUS,
                "Search radius",
                QgsProcessingParameterNumber.Integer,
                defaultValue=1000,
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
            QgsProcessingOutputVectorLayer(
                self.OUTPUT_NEARBY_SITES,
                "Nearby sites with distance",
            )
        )
        self.addOutput(
            QgsProcessingOutputVectorLayer(
                self.OUTPUT_SOIL_CLIP,
                "Clipped soil",
            )
        )

    def processAlgorithm(self, parameters, context, feedback):
        survey_layer = self.parameterAsVectorLayer(parameters, self.INPUT_SURVEY, context)
        sites_layer = self.parameterAsVectorLayer(parameters, self.INPUT_SITES, context)
        soil_layer = self.parameterAsVectorLayer(parameters, self.INPUT_SOIL, context)
        search_radius = self.parameterAsInt(parameters, self.SEARCH_RADIUS, context)
        output_dir = Path(self.parameterAsString(parameters, self.OUTPUT_DIR, context))

        if survey_layer is None:
            raise QgsProcessingException("A valid survey vector layer is required.")

        output_dir.mkdir(parents=True, exist_ok=True)

        results = {
            self.OUTPUT_NEARBY_SITES: "",
            self.OUTPUT_SOIL_CLIP: "",
        }

        if sites_layer is not None:
            search_buffer_path = str(output_dir / "_search_buffer.shp")
            nearby_sites_path = str(output_dir / "nearby_sites.shp")
            nearby_sites_dist_path = str(output_dir / "nearby_sites_dist.shp")

            feedback.pushInfo(f"Buffering survey by {search_radius} meters")
            search_buffer = processing.run(
                "native:buffer",
                {
                    "INPUT": survey_layer,
                    "DISTANCE": search_radius,
                    "SEGMENTS": 5,
                    "DISSOLVE": True,
                    "END_CAP_STYLE": 0,
                    "JOIN_STYLE": 0,
                    "MITER_LIMIT": 2,
                    "OUTPUT": search_buffer_path,
                },
                context=context,
                feedback=feedback,
                is_child_algorithm=True,
            )["OUTPUT"]

            if feedback.isCanceled():
                return results

            feedback.pushInfo("Clipping nearby sites by survey search buffer")
            nearby_sites = processing.run(
                "native:clip",
                {
                    "INPUT": sites_layer,
                    "OVERLAY": search_buffer,
                    "OUTPUT": nearby_sites_path,
                },
                context=context,
                feedback=feedback,
                is_child_algorithm=True,
            )["OUTPUT"]

            if feedback.isCanceled():
                return results

            hub_layer, hub_field = self._prepare_hub_layer(
                survey_layer=survey_layer,
                output_dir=output_dir,
                context=context,
                feedback=feedback,
            )

            feedback.pushInfo("Calculating distance from nearby sites to the survey layer")
            nearby_sites_dist = processing.run(
                "native:distancetonearesthubpoints",
                {
                    "INPUT": nearby_sites,
                    "HUBS": hub_layer,
                    "FIELD": hub_field,
                    "UNIT": 0,
                    "OUTPUT": nearby_sites_dist_path,
                },
                context=context,
                feedback=feedback,
                is_child_algorithm=True,
            )["OUTPUT"]

            results[self.OUTPUT_NEARBY_SITES] = nearby_sites_dist
        else:
            feedback.pushInfo("Input sites layer was not provided. Skipping nearby sites output.")

        if feedback.isCanceled():
            return results

        if soil_layer is not None:
            soil_clip_path = str(output_dir / "soil_clip.shp")

            feedback.pushInfo("Clipping soil layer by survey geometry")
            soil_clip = processing.run(
                "native:clip",
                {
                    "INPUT": soil_layer,
                    "OVERLAY": survey_layer,
                    "OUTPUT": soil_clip_path,
                },
                context=context,
                feedback=feedback,
                is_child_algorithm=True,
            )["OUTPUT"]

            results[self.OUTPUT_SOIL_CLIP] = soil_clip
        else:
            feedback.pushInfo("Input soil layer was not provided. Skipping soil clip output.")

        return results

    def _prepare_hub_layer(self, survey_layer, output_dir, context, feedback):
        field_names = survey_layer.fields().names()
        if field_names:
            return survey_layer, field_names[0]

        survey_hubs_path = str(output_dir / "_survey_hubs.shp")
        survey_hubs = processing.run(
            "native:addautoincrementalfield",
            {
                "INPUT": survey_layer,
                "FIELD_NAME": "hub_id",
                "START": 1,
                "MODULUS": 0,
                "GROUP_FIELDS": [],
                "SORT_EXPRESSION": "",
                "SORT_ASCENDING": True,
                "SORT_NULLS_FIRST": False,
                "OUTPUT": survey_hubs_path,
            },
            context=context,
            feedback=feedback,
            is_child_algorithm=True,
        )["OUTPUT"]
        return survey_hubs, "hub_id"
