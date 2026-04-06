import numpy as np
import pytest
from paleo_archaeology_plugin.core.scoring import (
    score_slope, score_tpi, score_aspect, score_elevation,
    score_water_distance, compute_composite,
)


class TestScoreSlope:
    def test_flat_terrain_scores_100(self):
        arr = np.array([0.0, 1.0, 2.0, 3.0])
        result = score_slope(arr)
        np.testing.assert_array_equal(result, [100, 100, 100, 100])

    def test_gentle_slope_scores_85(self):
        arr = np.array([4.0, 5.0, 8.0])
        result = score_slope(arr)
        np.testing.assert_array_equal(result, [85, 85, 85])

    def test_moderate_slope_scores_65(self):
        arr = np.array([10.0, 15.0])
        result = score_slope(arr)
        np.testing.assert_array_equal(result, [65, 65])

    def test_steep_slope_scores_35(self):
        arr = np.array([20.0, 25.0])
        result = score_slope(arr)
        np.testing.assert_array_equal(result, [35, 35])

    def test_very_steep_scores_10(self):
        arr = np.array([30.0, 45.0])
        result = score_slope(arr)
        np.testing.assert_array_equal(result, [10, 10])

    def test_nan_preserved(self):
        arr = np.array([5.0, np.nan])
        result = score_slope(arr)
        assert result[0] == 85
        assert np.isnan(result[1])


class TestScoreTpi:
    def test_ridge_scores_90(self):
        arr = np.array([1.0, 2.0])
        result = score_tpi(arr)
        np.testing.assert_array_equal(result, [90, 90])

    def test_slight_ridge_scores_80(self):
        arr = np.array([0.1, 0.3])
        result = score_tpi(arr)
        np.testing.assert_array_equal(result, [80, 80])

    def test_flat_scores_50(self):
        arr = np.array([0.0, -0.3])
        result = score_tpi(arr)
        np.testing.assert_array_equal(result, [50, 50])

    def test_valley_scores_20(self):
        arr = np.array([-1.0, -2.0])
        result = score_tpi(arr)
        np.testing.assert_array_equal(result, [20, 20])


class TestScoreAspect:
    def test_south_facing_scores_100(self):
        arr = np.array([135.0, 180.0, 225.0])
        result = score_aspect(arr)
        np.testing.assert_array_equal(result, [100, 100, 100])

    def test_north_facing_scores_30(self):
        arr = np.array([0.0, 350.0, 10.0])
        result = score_aspect(arr)
        np.testing.assert_array_equal(result, [30, 30, 30])

    def test_flat_scores_70(self):
        arr = np.array([-1.0])
        result = score_aspect(arr)
        np.testing.assert_array_equal(result, [70])


class TestScoreWaterDistance:
    def test_optimal_range_scores_100(self):
        arr = np.array([50.0, 150.0, 300.0])
        result = score_water_distance(arr)
        np.testing.assert_array_equal(result, [100, 100, 100])

    def test_too_close_scores_40(self):
        arr = np.array([10.0, 30.0])
        result = score_water_distance(arr)
        np.testing.assert_array_equal(result, [40, 40])

    def test_far_scores_25(self):
        arr = np.array([2000.0])
        result = score_water_distance(arr)
        np.testing.assert_array_equal(result, [25])


class TestComposite:
    def test_perfect_conditions(self):
        layers = {
            'slope': np.array([100.0]), 'tpi': np.array([90.0]),
            'water_distance': np.array([100.0]), 'aspect': np.array([100.0]),
            'elevation': np.array([100.0]),
        }
        weights = {'slope': 0.30, 'tpi': 0.25, 'water_distance': 0.20, 'aspect': 0.15, 'elevation': 0.10}
        result = compute_composite(layers, weights)
        expected = 100*0.30 + 90*0.25 + 100*0.20 + 100*0.15 + 100*0.10
        np.testing.assert_almost_equal(result[0], expected)

    def test_nan_propagation(self):
        layers = {
            'slope': np.array([np.nan]), 'tpi': np.array([90.0]),
            'water_distance': np.array([100.0]), 'aspect': np.array([100.0]),
            'elevation': np.array([100.0]),
        }
        weights = {'slope': 0.30, 'tpi': 0.25, 'water_distance': 0.20, 'aspect': 0.15, 'elevation': 0.10}
        result = compute_composite(layers, weights)
        assert np.isnan(result[0])

    def test_bonus_nearby_sites(self):
        layers = {
            'slope': np.array([85.0]), 'tpi': np.array([80.0]),
            'water_distance': np.array([100.0]), 'aspect': np.array([100.0]),
            'elevation': np.array([70.0]),
        }
        weights = {'slope': 0.30, 'tpi': 0.25, 'water_distance': 0.20, 'aspect': 0.15, 'elevation': 0.10}
        bonus = np.array([15.0])
        result = compute_composite(layers, weights, bonus=bonus)
        base = 85*0.30 + 80*0.25 + 100*0.20 + 100*0.15 + 70*0.10
        expected = min(base + 15.0, 100.0)
        np.testing.assert_almost_equal(result[0], expected)
