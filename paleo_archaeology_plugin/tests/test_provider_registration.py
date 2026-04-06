import importlib
import sys
import types


def _install_qgis_osgeo_stubs():
    qgis_module = types.ModuleType("qgis")
    qgis_core_module = types.ModuleType("qgis.core")
    qgis_processing_module = types.SimpleNamespace(run=lambda *args, **kwargs: {"OUTPUT": ""})

    class DummyAlgorithm:
        def __init__(self, *args, **kwargs):
            pass

    class DummyProvider:
        def __init__(self, *args, **kwargs):
            self.algorithms = []

        def addAlgorithm(self, algorithm):
            self.algorithms.append(algorithm)

        @staticmethod
        def icon(_provider=None):
            return None

    class DummyException(Exception):
        pass

    class DummyParameter:
        def __init__(self, *args, **kwargs):
            self.args = args
            self.kwargs = kwargs

    class DummyOutput(DummyParameter):
        pass

    class DummyProcessing:
        TypeVectorAnyGeometry = 0

    class DummyCoordinateReferenceSystem:
        def __init__(self, *args, **kwargs):
            pass

    qgis_core_module.QgsCoordinateReferenceSystem = DummyCoordinateReferenceSystem
    qgis_core_module.QgsProcessing = DummyProcessing
    qgis_core_module.QgsProcessingAlgorithm = DummyAlgorithm
    qgis_core_module.QgsProcessingException = DummyException
    qgis_core_module.QgsProcessingOutputFile = DummyOutput
    qgis_core_module.QgsProcessingOutputRasterLayer = DummyOutput
    qgis_core_module.QgsProcessingOutputVectorLayer = DummyOutput
    qgis_core_module.QgsProcessingParameterFile = DummyParameter
    qgis_core_module.QgsProcessingParameterFolderDestination = DummyParameter
    qgis_core_module.QgsProcessingParameterNumber = DummyParameter
    qgis_core_module.QgsProcessingParameterRasterLayer = DummyParameter
    qgis_core_module.QgsProcessingParameterString = DummyParameter
    qgis_core_module.QgsProcessingParameterVectorLayer = DummyParameter
    qgis_core_module.QgsProcessingProvider = DummyProvider

    qgis_module.processing = qgis_processing_module
    qgis_module.core = qgis_core_module

    osgeo_module = types.ModuleType("osgeo")
    gdal_module = types.SimpleNamespace(
        UseExceptions=lambda: None,
        GDT_Byte=1,
        GDT_Float32=6,
    )
    ogr_module = types.SimpleNamespace()
    osgeo_module.gdal = gdal_module
    osgeo_module.ogr = ogr_module

    sys.modules["qgis"] = qgis_module
    sys.modules["qgis.core"] = qgis_core_module
    sys.modules["osgeo"] = osgeo_module
    sys.modules["osgeo.gdal"] = gdal_module
    sys.modules["osgeo.ogr"] = ogr_module


def _clear_plugin_modules():
    for name in list(sys.modules):
        if name == "paleo_archaeology_plugin.provider" or name.startswith(
            "paleo_archaeology_plugin.algorithms."
        ):
            sys.modules.pop(name, None)


def test_trench_layout_algorithm_metadata():
    _install_qgis_osgeo_stubs()
    _clear_plugin_modules()

    module = importlib.import_module("paleo_archaeology_plugin.algorithms.trench_layout")
    algorithm = module.TrenchLayoutAlgorithm()

    assert algorithm.name() == "trench_layout"
    assert algorithm.displayName() == "08. 트렌치 배치"
    assert algorithm.groupId() == "paleo_analysis"
    assert module.TrenchLayoutAlgorithm.OUTPUT_TRENCH == "OUTPUT_TRENCH"


def test_project_exporter_algorithm_metadata():
    _install_qgis_osgeo_stubs()
    _clear_plugin_modules()

    module = importlib.import_module("paleo_archaeology_plugin.algorithms.project_exporter")
    algorithm = module.ProjectExporterAlgorithm()

    assert algorithm.name() == "project_exporter"
    assert algorithm.displayName() == "10. 납품 패키지"
    assert algorithm.groupId() == "paleo_analysis"
    assert module.ProjectExporterAlgorithm.OUTPUT_PACKAGE == "OUTPUT_PACKAGE"


def test_project_exporter_safe_title():
    _install_qgis_osgeo_stubs()
    _clear_plugin_modules()

    module = importlib.import_module("paleo_archaeology_plugin.algorithms.project_exporter")

    assert module._safe_package_title("양주 ○○리 유적 고지형분석") == "양주_○○리_유적_고지형분석"
    assert module._safe_package_title("  a/b:c  ") == "a_b_c"


def test_provider_registers_all_algorithms():
    _install_qgis_osgeo_stubs()
    _clear_plugin_modules()

    module = importlib.import_module("paleo_archaeology_plugin.provider")
    provider = module.PaleoArchaeologyProvider()
    provider.loadAlgorithms()

    assert [algorithm.name() for algorithm in provider.algorithms] == [
        "dem_preprocessing",
        "terrain_analysis",
        "hydro_analysis",
        "paleo_restoration",
        "external_data",
        "mcda_scoring",
        "citation_matcher",
        "trench_layout",
        "report_generator",
        "project_exporter",
        "batch_runner",
    ]


def test_batch_runner_algorithm_metadata():
    _install_qgis_osgeo_stubs()
    _clear_plugin_modules()

    module = importlib.import_module("paleo_archaeology_plugin.algorithms.batch_runner")
    algorithm = module.BatchRunnerAlgorithm()

    assert algorithm.name() == "batch_runner"
    assert algorithm.displayName() == "일괄 처리 (전체 파이프라인)"
    assert algorithm.groupId() == "paleo_analysis"
    assert module.BatchRunnerAlgorithm.OUTPUT_BATCH_DIR == "OUTPUT_DIR"
