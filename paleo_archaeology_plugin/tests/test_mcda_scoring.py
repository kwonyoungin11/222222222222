import importlib
import sys
import types

import numpy as np
import pytest


def _install_qgis_osgeo_stubs():
    qgis_module = types.ModuleType("qgis")
    qgis_core_module = types.ModuleType("qgis.core")
    qgis_processing_module = types.SimpleNamespace(run=lambda *args, **kwargs: {"OUTPUT": ""})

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

    class DummyProcessing:
        TypeVectorAnyGeometry = 0

    qgis_core_module.QgsProcessing = DummyProcessing
    qgis_core_module.QgsProcessingAlgorithm = DummyAlgorithm
    qgis_core_module.QgsProcessingException = DummyException
    qgis_core_module.QgsProcessingOutputRasterLayer = DummyOutput
    qgis_core_module.QgsProcessingOutputVectorLayer = DummyOutput
    qgis_core_module.QgsProcessingParameterFile = DummyParameter
    qgis_core_module.QgsProcessingParameterFolderDestination = DummyParameter
    qgis_core_module.QgsProcessingParameterRasterLayer = DummyParameter
    qgis_core_module.QgsProcessingParameterVectorLayer = DummyParameter

    qgis_module.processing = qgis_processing_module
    qgis_module.core = qgis_core_module

    osgeo_module = types.ModuleType("osgeo")
    gdal_module = types.SimpleNamespace(
        UseExceptions=lambda: None,
        GDT_Byte=1,
        GDT_Float32=6,
    )
    osgeo_module.gdal = gdal_module

    sys.modules["qgis"] = qgis_module
    sys.modules["qgis.core"] = qgis_core_module
    sys.modules["osgeo"] = osgeo_module
    sys.modules["osgeo.gdal"] = gdal_module


def _load_module():
    _install_qgis_osgeo_stubs()
    sys.modules.pop("paleo_archaeology_plugin.algorithms.mcda_scoring", None)
    return importlib.import_module("paleo_archaeology_plugin.algorithms.mcda_scoring")


def test_extract_weights_reads_variables_dict():
    module = _load_module()

    weights = module._extract_weights(
        {
            "variables": {
                "slope": {"weight": "0.40"},
                "aspect": {"weight": 0.05},
            }
        }
    )

    assert weights == {
        "slope": 0.40,
        "tpi": 0.25,
        "water_distance": 0.20,
        "aspect": 0.05,
        "elevation": 0.10,
    }


def test_load_weights_reads_json_file(tmp_path):
    module = _load_module()
    weights_file = tmp_path / "weights.json"
    weights_file.write_text(
        '{"variables":{"tpi":{"weight":0.4},"water_distance":{"weight":0.1}}}',
        encoding="utf-8",
    )

    weights = module._load_weights(str(weights_file))

    assert weights == {
        "slope": 0.30,
        "tpi": 0.40,
        "water_distance": 0.10,
        "aspect": 0.15,
        "elevation": 0.10,
    }


def test_reallocate_water_weight_merges_into_elevation():
    module = _load_module()

    adjusted = module._reallocate_water_weight(module.DEFAULT_WEIGHTS)

    assert adjusted["slope"] == 0.30
    assert adjusted["tpi"] == 0.25
    assert adjusted["aspect"] == 0.15
    assert adjusted["elevation"] == pytest.approx(0.30)
    assert "water_distance" not in adjusted


def test_classify_scores_uses_requested_grade_thresholds():
    module = _load_module()
    composite = np.array([[80.0, 60.0, 40.0, 10.0, np.nan]])

    classified = module._classify_scores(composite)

    np.testing.assert_array_equal(classified, np.array([[1, 2, 3, 4, 0]], dtype=np.uint8))


def test_grade_counts_ignore_nodata():
    module = _load_module()
    composite = np.array([90.0, 74.0, 54.0, 20.0, np.nan])

    counts = module._grade_counts(composite)

    assert counts == {1: 1, 2: 1, 3: 1, 4: 1}
