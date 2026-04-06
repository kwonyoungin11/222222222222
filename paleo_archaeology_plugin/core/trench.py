"""Geometry helpers for trench layout and terrain key-point extraction."""

from __future__ import annotations

import numpy as np

try:
    from scipy.ndimage import maximum_filter
except ImportError:  # pragma: no cover - exercised only when SciPy is unavailable.
    def maximum_filter(
        arr: np.ndarray,
        size: int = 3,
        mode: str = "nearest",
    ) -> np.ndarray:
        """Fallback for scipy.ndimage.maximum_filter using numpy only."""
        if mode != "nearest":
            raise ValueError("fallback maximum_filter only supports mode='nearest'")
        if size <= 0:
            raise ValueError("size must be positive")

        pad = size // 2
        padded = np.pad(arr, pad_width=pad, mode="edge")
        windows = np.lib.stride_tricks.sliding_window_view(padded, (size, size))
        return windows.max(axis=(-2, -1))


def generate_grid_trenches(
    bbox: tuple[float, float, float, float],
    spacing: float,
    trench_width: float = 5.0,
    trench_length: float = 20.0,
) -> list[list[tuple[float, float]]]:
    """Generate regularly spaced trench rectangles inside a bounding box."""
    if spacing < 0:
        raise ValueError("spacing must be non-negative")
    if trench_width <= 0 or trench_length <= 0:
        raise ValueError("trench dimensions must be positive")

    xmin, ymin, xmax, ymax = bbox
    if xmax <= xmin or ymax <= ymin:
        return []

    start_x = xmin + spacing
    start_y = ymin + spacing
    max_x = xmax - trench_width
    max_y = ymax - trench_length

    if start_x > max_x or start_y > max_y:
        return []

    x_positions = np.arange(start_x, max_x + 1e-9, spacing + trench_width)
    y_positions = np.arange(start_y, max_y + 1e-9, spacing + trench_length)

    trenches: list[list[tuple[float, float]]] = []
    for y in y_positions:
        for x in x_positions:
            ring = [
                (float(x), float(y)),
                (float(x + trench_width), float(y)),
                (float(x + trench_width), float(y + trench_length)),
                (float(x), float(y + trench_length)),
                (float(x), float(y)),
            ]
            trenches.append(ring)

    return trenches


def find_key_terrain_points(
    tpi: np.ndarray,
    slope: np.ndarray,
    geo_transform: tuple[float, float, float, float, float, float],
    tpi_threshold: float = 1.0,
    slope_break_threshold: float = 10.0,
) -> list[dict[str, float | str]]:
    """Extract local TPI peaks and strong slope breaks as georeferenced points."""
    tpi_arr = np.asarray(tpi, dtype=float)
    slope_arr = np.asarray(slope, dtype=float)

    if tpi_arr.shape != slope_arr.shape:
        raise ValueError("tpi and slope must share the same shape")

    tpi_surface = np.nan_to_num(tpi_arr, nan=-np.inf)
    tpi_local_max = maximum_filter(tpi_surface, size=3, mode="nearest")
    tpi_peak_mask = (
        np.isfinite(tpi_arr)
        & (tpi_arr >= tpi_threshold)
        & (tpi_surface == tpi_local_max)
    )

    slope_gradient = np.abs(np.gradient(np.nan_to_num(slope_arr, nan=0.0), axis=0))
    slope_break_mask = np.isfinite(slope_arr) & (slope_gradient >= slope_break_threshold)

    points: list[dict[str, float | str]] = []
    for row, col in np.argwhere(tpi_peak_mask):
        x, y = _pixel_center_to_map(row, col, geo_transform)
        points.append(
            {
                "x": x,
                "y": y,
                "reason": "tpi_peak",
                "value": float(tpi_arr[row, col]),
            }
        )

    for row, col in np.argwhere(slope_break_mask):
        x, y = _pixel_center_to_map(row, col, geo_transform)
        points.append(
            {
                "x": x,
                "y": y,
                "reason": "slope_break",
                "value": float(slope_gradient[row, col]),
            }
        )

    return points


def _pixel_center_to_map(
    row: int,
    col: int,
    geo_transform: tuple[float, float, float, float, float, float],
) -> tuple[float, float]:
    """Convert a raster row/column index into a map-space cell-center coordinate."""
    origin_x, pixel_width, rot_x, origin_y, rot_y, pixel_height = geo_transform
    pixel_col = col + 0.5
    pixel_row = row + 0.5
    x = origin_x + pixel_col * pixel_width + pixel_row * rot_x
    y = origin_y + pixel_col * rot_y + pixel_row * pixel_height
    return float(x), float(y)
