import importlib
import sys
import types
from pathlib import Path


def _install_qgis_stubs():
    qgis_module = types.ModuleType("qgis")
    qgis_core_module = types.ModuleType("qgis.core")

    class DummyAlgorithm:
        pass

    class DummyException(Exception):
        pass

    class DummyParameter:
        def __init__(self, *args, **kwargs):
            self.args = args
            self.kwargs = kwargs

    class DummyOutput(DummyParameter):
        pass

    qgis_core_module.QgsProcessingAlgorithm = DummyAlgorithm
    qgis_core_module.QgsProcessingException = DummyException
    qgis_core_module.QgsProcessingOutputFile = DummyOutput
    qgis_core_module.QgsProcessingParameterFile = DummyParameter
    qgis_core_module.QgsProcessingParameterFolderDestination = DummyParameter
    qgis_core_module.QgsProcessingParameterString = DummyParameter

    qgis_module.core = qgis_core_module

    sys.modules["qgis"] = qgis_module
    sys.modules["qgis.core"] = qgis_core_module


def _load_module():
    _install_qgis_stubs()
    sys.modules.pop("paleo_archaeology_plugin.algorithms.report_generator", None)
    return importlib.import_module("paleo_archaeology_plugin.algorithms.report_generator")


def test_build_weights_list_formats_optimal_values():
    module = _load_module()

    weights = module._build_weights_list(
        {
            "variables": {
                "slope": {
                    "weight": 0.3,
                    "optimal_range": [3, 8],
                    "unit": "degree",
                    "citation": "Vogel 2016",
                    "doi": "10.1002/gea.21560",
                },
                "tpi": {
                    "weight": 0.25,
                    "optimal": "positive",
                },
            }
        }
    )

    assert weights == [
        {
            "name": "경사도",
            "weight": 0.3,
            "weight_text": "30%",
            "optimal": "3-8 °",
            "citation": "Vogel 2016",
            "doi": "10.1002/gea.21560",
        },
        {
            "name": "TPI",
            "weight": 0.25,
            "weight_text": "25%",
            "optimal": "양의 지형지수",
            "citation": "",
            "doi": "",
        },
    ]


def test_collect_references_deduplicates_weights_and_citations():
    module = _load_module()

    references = module._collect_references(
        [
            {
                "citation": "Vogel 2016",
                "doi": "10.1002/gea.21560",
            }
        ],
        [
            {
                "citations": [
                    {
                        "citation": "Vogel 2016",
                        "doi": "10.1002/gea.21560",
                    },
                    {
                        "citation": "Schneider 2017",
                        "doi": "10.1002/arp.1571",
                    },
                ]
            }
        ],
    )

    assert references == [
        {
            "citation": "Vogel 2016",
            "doi": "10.1002/gea.21560",
        },
        {
            "citation": "Schneider 2017",
            "doi": "10.1002/arp.1571",
        },
    ]


def test_template_renders_requested_sections():
    template_path = (
        Path(__file__).resolve().parents[1] / "templates" / "report_template.html"
    )
    html = template_path.read_text(encoding="utf-8")

    assert "1.조사개요" in html
    assert "2.분석방법론" in html
    assert "4.충적층분포현황" in html
    assert "5.주변유적현황" in html
    assert "7.구역별상세근거" in html
    assert "9.참고문헌" in html
    assert "class=\"evidence\"" in html
    assert ".citation" in html
