from __future__ import annotations

from pathlib import Path

from qgis import processing
from qgis.core import (
    QgsProcessing,
    QgsProcessingAlgorithm,
    QgsProcessingException,
    QgsProcessingOutputFile,
    QgsProcessingParameterFile,
    QgsProcessingParameterFolderDestination,
    QgsProcessingParameterNumber,
    QgsProcessingParameterRasterLayer,
    QgsProcessingParameterString,
    QgsProcessingParameterVectorLayer,
)


class BatchRunnerAlgorithm(QgsProcessingAlgorithm):
    INPUT_DEM = "INPUT_DEM"
    INPUT_SURVEYS = "INPUT_SURVEYS"
    BUFFER_DISTANCE = "BUFFER_DISTANCE"
    WEIGHTS_FILE = "WEIGHTS_FILE"
    CITATION_DB = "CITATION_DB"
    PROJECT_TITLE = "PROJECT_TITLE"
    OUTPUT_DIR = "OUTPUT_DIR"

    OUTPUT_BATCH_DIR = "OUTPUT_DIR"

    def createInstance(self):
        return BatchRunnerAlgorithm()

    def name(self):
        return "batch_runner"

    def displayName(self):
        return "일괄 처리 (전체 파이프라인)"

    def group(self):
        return "고지형분석"

    def groupId(self):
        return "paleo_analysis"

    def shortHelpString(self):
        return (
            "복수 조사구역을 순회하며 DEM 전처리, 지형/수계 분석, MCDA 점수화, "
            "출처 매칭, 트렌치 배치를 일괄 실행합니다."
        )

    def initAlgorithm(self, config=None):
        self.addParameter(QgsProcessingParameterRasterLayer(self.INPUT_DEM, "DEM 래스터"))
        self.addParameter(
            QgsProcessingParameterVectorLayer(
                self.INPUT_SURVEYS,
                "조사구역 (복수 피처 가능)",
                [QgsProcessing.TypeVectorAnyGeometry],
            )
        )
        self.addParameter(
            QgsProcessingParameterNumber(
                self.BUFFER_DISTANCE,
                "버퍼 거리 (m)",
                QgsProcessingParameterNumber.Integer,
                defaultValue=500,
                minValue=0,
            )
        )
        self.addParameter(
            QgsProcessingParameterFile(
                self.WEIGHTS_FILE,
                "가중치 JSON",
                extension="json",
                optional=True,
            )
        )
        self.addParameter(
            QgsProcessingParameterFile(
                self.CITATION_DB,
                "출처 DB JSON",
                extension="json",
                optional=True,
            )
        )
        self.addParameter(
            QgsProcessingParameterString(
                self.PROJECT_TITLE,
                "프로젝트 제목 접두사",
                defaultValue="조사구역",
            )
        )
        self.addParameter(
            QgsProcessingParameterFolderDestination(
                self.OUTPUT_DIR,
                "출력 폴더",
            )
        )
        self.addOutput(QgsProcessingOutputFile(self.OUTPUT_BATCH_DIR, "배치 출력 폴더"))

    def processAlgorithm(self, parameters, context, feedback):
        dem_layer = self.parameterAsRasterLayer(parameters, self.INPUT_DEM, context)
        surveys_layer = self.parameterAsVectorLayer(parameters, self.INPUT_SURVEYS, context)
        buffer_distance = self.parameterAsInt(parameters, self.BUFFER_DISTANCE, context)
        weights_file = self.parameterAsString(parameters, self.WEIGHTS_FILE, context).strip()
        citation_db = self.parameterAsString(parameters, self.CITATION_DB, context).strip()
        project_title = self.parameterAsString(parameters, self.PROJECT_TITLE, context).strip() or "조사구역"
        output_dir = Path(self.parameterAsString(parameters, self.OUTPUT_DIR, context))

        if dem_layer is None:
            raise QgsProcessingException("A valid DEM raster layer is required.")
        if surveys_layer is None:
            raise QgsProcessingException("A valid survey vector layer is required.")

        feature_count = surveys_layer.featureCount()
        if feature_count <= 0:
            raise QgsProcessingException("The survey layer does not contain any features to process.")

        output_dir.mkdir(parents=True, exist_ok=True)
        feedback.pushInfo(f"총 {feature_count}개 조사구역 처리 시작")

        for index, feature in enumerate(surveys_layer.getFeatures(), start=1):
            if feedback.isCanceled():
                break

            zone_name = f"{self._sanitize_name(project_title)}_{index:02d}"
            zone_dir = output_dir / zone_name
            zone_dir.mkdir(parents=True, exist_ok=True)
            feedback.pushInfo(f"[{index}/{feature_count}] {zone_name} 처리 중")

            single_survey_path = self._write_single_feature_layer(
                surveys_layer,
                feature,
                zone_dir / "_survey_feature.shp",
                context,
            )

            dem_results = processing.run(
                "paleoarchaeology:dem_preprocessing",
                {
                    "INPUT_DEM": dem_layer,
                    "INPUT_SURVEY": single_survey_path,
                    "BUFFER_DISTANCE": buffer_distance,
                    "OUTPUT_DIR": str(zone_dir),
                },
                context=context,
                feedback=feedback,
                is_child_algorithm=True,
            )
            if feedback.isCanceled():
                break

            terrain_results = processing.run(
                "paleoarchaeology:terrain_analysis",
                {
                    "INPUT_DEM": dem_results["OUTPUT_DEM_CLIP"],
                    "OUTPUT_DIR": str(zone_dir),
                },
                context=context,
                feedback=feedback,
                is_child_algorithm=True,
            )
            if feedback.isCanceled():
                break

            hydro_results = processing.run(
                "paleoarchaeology:hydro_analysis",
                {
                    "INPUT_DEM": dem_results["OUTPUT_DEM_CLIP"],
                    "OUTPUT_DIR": str(zone_dir),
                },
                context=context,
                feedback=feedback,
                is_child_algorithm=True,
            )
            if feedback.isCanceled():
                break

            mcda_params = {
                "INPUT_SLOPE": terrain_results["OUTPUT_SLOPE"],
                "INPUT_ASPECT": terrain_results["OUTPUT_ASPECT"],
                "INPUT_TPI": terrain_results["OUTPUT_TPI"],
                "INPUT_DEM": dem_results["OUTPUT_DEM_CLIP"],
                "INPUT_WATER_DIST": hydro_results["OUTPUT_WATER_DISTANCE"],
                "OUTPUT_DIR": str(zone_dir),
            }
            if weights_file:
                mcda_params["WEIGHTS_FILE"] = weights_file

            mcda_results = processing.run(
                "paleoarchaeology:mcda_scoring",
                mcda_params,
                context=context,
                feedback=feedback,
                is_child_algorithm=True,
            )
            if feedback.isCanceled():
                break

            if citation_db:
                processing.run(
                    "paleoarchaeology:citation_matcher",
                    {
                        "INPUT_ZONES": mcda_results["OUTPUT_ZONES"],
                        "INPUT_SLOPE": terrain_results["OUTPUT_SLOPE"],
                        "INPUT_TPI": terrain_results["OUTPUT_TPI"],
                        "INPUT_ASPECT": terrain_results["OUTPUT_ASPECT"],
                        "INPUT_WATER_DIST": hydro_results["OUTPUT_WATER_DISTANCE"],
                        "INPUT_CITATION_DB": citation_db,
                        "OUTPUT_DIR": str(zone_dir),
                    },
                    context=context,
                    feedback=feedback,
                    is_child_algorithm=True,
                )
                if feedback.isCanceled():
                    break

            processing.run(
                "paleoarchaeology:trench_layout",
                {
                    "INPUT_ZONES": mcda_results["OUTPUT_ZONES"],
                    "INPUT_TPI": terrain_results["OUTPUT_TPI"],
                    "INPUT_SLOPE": terrain_results["OUTPUT_SLOPE"],
                    "OUTPUT_DIR": str(zone_dir),
                },
                context=context,
                feedback=feedback,
                is_child_algorithm=True,
            )
            if feedback.isCanceled():
                break

            feedback.setProgress(int(index * 100 / feature_count))

        if feedback.isCanceled():
            feedback.pushInfo("배치 처리가 사용자 요청으로 중단되었습니다.")
        else:
            feedback.pushInfo(f"전체 {feature_count}개 구역 처리 완료")

        return {self.OUTPUT_BATCH_DIR: str(output_dir)}

    def _write_single_feature_layer(self, surveys_layer, feature, output_path: Path, context) -> str:
        from qgis.core import QgsFeature, QgsVectorFileWriter, QgsVectorLayer, QgsWkbTypes

        geometry_name = QgsWkbTypes.displayString(surveys_layer.wkbType())
        if not geometry_name or geometry_name == "Unknown":
            raise QgsProcessingException("Could not determine the survey geometry type.")

        layer_uri = f"{geometry_name}?crs={surveys_layer.crs().authid()}"
        temp_layer = QgsVectorLayer(layer_uri, output_path.stem, "memory")
        if not temp_layer.isValid():
            raise QgsProcessingException("Failed to create the temporary memory layer.")

        provider = temp_layer.dataProvider()
        provider.addAttributes(list(surveys_layer.fields()))
        temp_layer.updateFields()

        temp_feature = QgsFeature(temp_layer.fields())
        temp_feature.setGeometry(feature.geometry())
        temp_feature.setAttributes(feature.attributes())
        add_result = provider.addFeatures([temp_feature])
        add_success = add_result[0] if isinstance(add_result, tuple) else add_result
        if not add_success:
            raise QgsProcessingException("Failed to copy the current survey feature to a memory layer.")

        temp_layer.updateExtents()

        if hasattr(QgsVectorFileWriter, "writeAsVectorFormatV3"):
            options = QgsVectorFileWriter.SaveVectorOptions()
            options.driverName = "ESRI Shapefile"
            options.fileEncoding = "UTF-8"
            result = QgsVectorFileWriter.writeAsVectorFormatV3(
                temp_layer,
                str(output_path),
                context.transformContext(),
                options,
            )
        else:
            result = QgsVectorFileWriter.writeAsVectorFormat(
                temp_layer,
                str(output_path),
                "UTF-8",
                surveys_layer.crs(),
                "ESRI Shapefile",
            )

        error_code = result[0] if isinstance(result, tuple) else result
        if error_code != QgsVectorFileWriter.NoError:
            raise QgsProcessingException(f"Failed to write the single-feature survey layer: {output_path}")

        return str(output_path)

    def _sanitize_name(self, value: str) -> str:
        sanitized = value.replace("/", "_").replace("\\", "_").strip()
        return sanitized or "조사구역"
