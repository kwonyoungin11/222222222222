from __future__ import annotations

import re
import shutil
from pathlib import Path

from qgis.core import (
    QgsProcessingAlgorithm,
    QgsProcessingException,
    QgsProcessingOutputFile,
    QgsProcessingParameterFolderDestination,
    QgsProcessingParameterString,
)


GIS_DATA_PATTERNS = ("*.tif", "*.shp", "*.shx", "*.dbf", "*.prj", "*.cpg")
REPORT_PATTERNS = ("*.html", "*.pdf")
LOG_PATTERNS = ("*.txt",)
LAYOUT_NAME = "고지형분석도면"
MAP_PDF_NAME = "고지형분석도.pdf"
SUBTITLE_TEXT = (
    "고지형분석(MCDA) | "
    "Vogel et al.(2016) / Schneider et al.(2017) / Gyucha et al.(2011)"
)


def _safe_package_title(title: str) -> str:
    safe_title = re.sub(r"\s+", "_", title.strip())
    safe_title = re.sub(r'[\\/:*?"<>|]+', "_", safe_title)
    safe_title = re.sub(r"_+", "_", safe_title).strip("._ ")
    return safe_title or "project_package"


def _copy_globbed_files(
    source_dir: Path,
    destination_dir: Path,
    patterns: tuple[str, ...],
    *,
    skip_private: bool = False,
) -> list[Path]:
    copied_files: list[Path] = []

    for pattern in patterns:
        for source_path in sorted(source_dir.glob(pattern)):
            if not source_path.is_file():
                continue
            if skip_private and source_path.name.startswith("_"):
                continue

            destination_path = destination_dir / source_path.name
            shutil.copy2(source_path, destination_path)
            copied_files.append(destination_path)

    return copied_files


def _copy_directory_files(source_dir: Path, destination_dir: Path) -> list[Path]:
    copied_files: list[Path] = []

    for source_path in sorted(source_dir.iterdir()):
        if not source_path.is_file():
            continue

        destination_path = destination_dir / source_path.name
        shutil.copy2(source_path, destination_path)
        copied_files.append(destination_path)

    return copied_files


class ProjectExporterAlgorithm(QgsProcessingAlgorithm):
    INPUT_DIR = "INPUT_DIR"
    PROJECT_TITLE = "PROJECT_TITLE"
    OUTPUT_DIR = "OUTPUT_DIR"

    OUTPUT_PACKAGE = "OUTPUT_PACKAGE"

    def createInstance(self):
        return ProjectExporterAlgorithm()

    def name(self):
        return "project_exporter"

    def displayName(self):
        return "10. 납품 패키지"

    def group(self):
        return "고지형분석"

    def groupId(self):
        return "paleo_analysis"

    def shortHelpString(self):
        return ".qgz 프로젝트, PDF 도면, 보고서, GIS 데이터를 구조화된 납품 폴더로 정리합니다."

    def initAlgorithm(self, config=None):
        self.addParameter(
            QgsProcessingParameterString(
                self.INPUT_DIR,
                "분석 결과 폴더 경로",
            )
        )
        self.addParameter(
            QgsProcessingParameterString(
                self.PROJECT_TITLE,
                "프로젝트 제목",
                defaultValue="○○지구 고지형분석",
            )
        )
        self.addParameter(
            QgsProcessingParameterFolderDestination(
                self.OUTPUT_DIR,
                "납품 출력 폴더",
            )
        )
        self.addOutput(QgsProcessingOutputFile(self.OUTPUT_PACKAGE, "납품 패키지"))

    def processAlgorithm(self, parameters, context, feedback):
        from qgis.core import QgsProject

        input_dir = Path(self.parameterAsString(parameters, self.INPUT_DIR, context)).expanduser()
        project_title = self.parameterAsString(parameters, self.PROJECT_TITLE, context).strip() or "○○지구 고지형분석"
        output_root = Path(self.parameterAsString(parameters, self.OUTPUT_DIR, context)).expanduser()

        if not input_dir.is_dir():
            raise QgsProcessingException(f"Input directory was not found: {input_dir}")

        output_root.mkdir(parents=True, exist_ok=True)

        package_dir = output_root / _safe_package_title(project_title)
        package_dirs = {
            "maps": package_dir / "01_도면",
            "report": package_dir / "02_보고서",
            "gis": package_dir / "03_GIS데이터",
            "styles": package_dir / "03_GIS데이터" / "styles",
            "project": package_dir / "04_프로젝트",
            "log": package_dir / "05_로그",
        }

        for directory in package_dirs.values():
            directory.mkdir(parents=True, exist_ok=True)

        feedback.pushInfo("GIS 데이터를 복사합니다.")
        _copy_globbed_files(input_dir, package_dirs["gis"], GIS_DATA_PATTERNS, skip_private=True)
        feedback.setProgress(20)
        if feedback.isCanceled():
            return {self.OUTPUT_PACKAGE: str(package_dir)}

        plugin_styles_dir = Path(__file__).resolve().parents[1] / "styles"
        if plugin_styles_dir.is_dir():
            _copy_directory_files(plugin_styles_dir, package_dirs["styles"])
        else:
            feedback.pushInfo(f"스타일 디렉터리가 없어 건너뜁니다: {plugin_styles_dir}")

        feedback.pushInfo("보고서 파일을 복사합니다.")
        _copy_globbed_files(input_dir, package_dirs["report"], REPORT_PATTERNS)
        feedback.setProgress(40)
        if feedback.isCanceled():
            return {self.OUTPUT_PACKAGE: str(package_dir)}

        feedback.pushInfo("현재 QGIS 프로젝트를 저장합니다.")
        project_path = package_dirs["project"] / "project.qgz"
        if not QgsProject.instance().write(str(project_path)):
            raise QgsProcessingException(f"Failed to save QGIS project: {project_path}")
        feedback.setProgress(60)
        if feedback.isCanceled():
            return {self.OUTPUT_PACKAGE: str(package_dir)}

        feedback.pushInfo("A4 PDF 도면을 생성합니다.")
        map_pdf_path = package_dirs["maps"] / MAP_PDF_NAME
        self._create_map_pdf(project_title, map_pdf_path)
        feedback.setProgress(90)
        if feedback.isCanceled():
            return {self.OUTPUT_PACKAGE: str(package_dir)}

        feedback.pushInfo("텍스트 로그를 복사합니다.")
        _copy_globbed_files(input_dir, package_dirs["log"], LOG_PATTERNS)
        feedback.setProgress(100)
        feedback.pushInfo(f"납품 패키지 생성 완료: {package_dir}")

        return {self.OUTPUT_PACKAGE: str(package_dir)}

    def _create_map_pdf(self, project_title: str, pdf_path: Path) -> None:
        from qgis.core import (
            QgsLayoutExporter,
            QgsLayoutItemLabel,
            QgsLayoutItemLegend,
            QgsLayoutItemMap,
            QgsLayoutItemScaleBar,
            QgsLayoutSize,
            QgsPrintLayout,
            QgsProject,
            QgsRectangle,
            QgsUnitTypes,
        )
        from qgis.PyQt.QtCore import QRectF, Qt
        from qgis.PyQt.QtGui import QFont

        try:
            from qgis.utils import iface
        except ImportError:
            iface = None

        project = QgsProject.instance()
        manager = project.layoutManager()
        existing_layout = manager.layoutByName(LAYOUT_NAME)
        if existing_layout is not None:
            manager.removeLayout(existing_layout)

        layout = QgsPrintLayout(project)
        layout.initializeDefaults()
        layout.setName(LAYOUT_NAME)

        page = layout.pageCollection().pages()[0]
        page.setPageSize(QgsLayoutSize(210, 297, QgsUnitTypes.LayoutMillimeters))

        map_item = QgsLayoutItemMap(layout)
        layout.addLayoutItem(map_item)
        map_item.attemptSetSceneRect(QRectF(10, 28, 190, 195))
        map_item.setFrameEnabled(True)
        map_item.setExtent(self._resolve_map_extent(project, iface, QgsRectangle))

        title_item = QgsLayoutItemLabel(layout)
        layout.addLayoutItem(title_item)
        title_item.setText(project_title)
        title_item.setFont(QFont("맑은 고딕", 14, QFont.Bold))
        title_item.setHAlign(Qt.AlignHCenter)
        title_item.attemptSetSceneRect(QRectF(10, 5, 190, 12))

        subtitle_item = QgsLayoutItemLabel(layout)
        layout.addLayoutItem(subtitle_item)
        subtitle_item.setText(SUBTITLE_TEXT)
        subtitle_item.setFont(QFont("맑은 고딕", 6))
        subtitle_item.setHAlign(Qt.AlignHCenter)
        subtitle_item.attemptSetSceneRect(QRectF(10, 17, 190, 6))

        legend = QgsLayoutItemLegend(layout)
        legend.setTitle("범례")
        legend.setFrameEnabled(True)
        legend.setAutoUpdateModel(True)
        layout.addLayoutItem(legend)
        legend.attemptSetSceneRect(QRectF(145, 230, 60, 55))

        scalebar = QgsLayoutItemScaleBar(layout)
        scalebar.setLinkedMap(map_item)
        scalebar.setUnits(QgsUnitTypes.DistanceMeters)
        scalebar.setStyle("Single Box")
        scalebar.setNumberOfSegments(4)
        scalebar.setUnitsPerSegment(500)
        layout.addLayoutItem(scalebar)
        scalebar.attemptSetSceneRect(QRectF(10, 232, 80, 12))

        manager.addLayout(layout)

        exporter = QgsLayoutExporter(layout)
        settings = QgsLayoutExporter.PdfExportSettings()
        settings.dpi = 300
        export_result = exporter.exportToPdf(str(pdf_path), settings)

        if export_result != QgsLayoutExporter.Success:
            raise QgsProcessingException(f"Failed to export layout PDF (code: {export_result})")

    def _resolve_map_extent(self, project, iface, rectangle_class):
        canvas = iface.mapCanvas() if iface is not None and hasattr(iface, "mapCanvas") else None
        if canvas is not None:
            canvas_extent = canvas.extent()
            if canvas_extent is not None and not canvas_extent.isEmpty():
                return canvas_extent

        combined_extent = None
        for layer in project.mapLayers().values():
            layer_extent = layer.extent()
            if layer_extent is None or layer_extent.isEmpty():
                continue

            if combined_extent is None:
                combined_extent = rectangle_class(
                    layer_extent.xMinimum(),
                    layer_extent.yMinimum(),
                    layer_extent.xMaximum(),
                    layer_extent.yMaximum(),
                )
            else:
                combined_extent.combineExtentWith(layer_extent)

        if combined_extent is None or combined_extent.isEmpty():
            raise QgsProcessingException("Could not determine a valid map extent from the canvas or project layers.")

        return combined_extent
