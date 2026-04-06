import numpy as np

from paleo_archaeology_plugin.core.trench import (
    find_key_terrain_points,
    generate_grid_trenches,
)


def test_basic_grid():
    trenches = generate_grid_trenches((0.0, 0.0, 100.0, 100.0), spacing=20.0)

    assert trenches
    for ring in trenches:
        assert len(ring) == 5
        assert ring[0] == ring[-1]
        assert ring[1][0] - ring[0][0] == 5.0
        assert ring[2][1] - ring[1][1] == 20.0


def test_wider_spacing_fewer_trenches():
    dense = generate_grid_trenches((0.0, 0.0, 100.0, 100.0), spacing=20.0)
    sparse = generate_grid_trenches((0.0, 0.0, 100.0, 100.0), spacing=40.0)

    assert len(sparse) < len(dense)


def test_empty_bbox():
    trenches = generate_grid_trenches((0.0, 0.0, 3.0, 3.0), spacing=20.0)

    assert trenches == []


def test_finds_tpi_peaks():
    tpi = np.zeros((5, 5), dtype=float)
    tpi[1, 1] = 2.0
    tpi[3, 3] = 3.0
    slope = np.zeros((5, 5), dtype=float)

    points = find_key_terrain_points(tpi, slope, (100.0, 10.0, 0.0, 200.0, 0.0, -10.0))
    peak_points = [point for point in points if point["reason"] == "tpi_peak"]

    assert len(peak_points) == 2
    assert {point["value"] for point in peak_points} == {2.0, 3.0}


def test_finds_slope_break():
    tpi = np.zeros((5, 5), dtype=float)
    slope = np.array(
        [
            [30.0, 30.0, 30.0, 30.0, 30.0],
            [30.0, 30.0, 30.0, 30.0, 30.0],
            [0.0, 0.0, 0.0, 0.0, 0.0],
            [0.0, 0.0, 0.0, 0.0, 0.0],
            [0.0, 0.0, 0.0, 0.0, 0.0],
        ]
    )

    points = find_key_terrain_points(tpi, slope, (0.0, 1.0, 0.0, 5.0, 0.0, -1.0))
    break_points = [point for point in points if point["reason"] == "slope_break"]

    assert break_points
    assert all(point["value"] >= 10.0 for point in break_points)
