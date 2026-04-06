"""순수 점수화 함수 — QGIS 의존성 없음, numpy만 사용."""
import numpy as np


def score_slope(arr: np.ndarray) -> np.ndarray:
    """경사도(도) → 점수 (Vogel et al. 2016, doi:10.1002/gea.21560)"""
    score = np.where(arr <= 3,  100,
            np.where(arr <= 8,   85,
            np.where(arr <= 15,  65,
            np.where(arr <= 25,  35, 10))))
    return np.where(np.isnan(arr), np.nan, score.astype(float))


def score_tpi(arr: np.ndarray) -> np.ndarray:
    """TPI(표준편차 정규화) → 점수 (Schneider et al. 2017, doi:10.1002/arp.1571)"""
    score = np.where(arr > 0.5,   90,
            np.where(arr > 0.0,   80,
            np.where(arr > -0.5,  50,
                                  20)))
    return np.where(np.isnan(arr), np.nan, score.astype(float))


def score_aspect(arr: np.ndarray) -> np.ndarray:
    """사면향(0-360도) → 점수 (Legg & Anderton 2010, doi:10.1002/gea.20335)
    -1은 평탄지."""
    score = np.where(arr < 0, 70,
            np.where((arr >= 135) & (arr <= 225), 100,
            np.where(((arr >= 90) & (arr < 135)) | ((arr > 225) & (arr <= 270)), 80,
            np.where(((arr >= 45) & (arr < 90)) | ((arr > 270) & (arr <= 315)), 55,
                     30))))
    return np.where(np.isnan(arr), np.nan, score.astype(float))


def score_elevation(arr: np.ndarray) -> np.ndarray:
    """상대 표고 → 점수. 중간 표고대(p20-p80)가 유리."""
    valid = arr[~np.isnan(arr)]
    if len(valid) == 0:
        return np.full_like(arr, np.nan)
    p20 = np.percentile(valid, 20)
    p40 = np.percentile(valid, 40)
    p80 = np.percentile(valid, 80)
    score = np.where((arr >= p40) & (arr <= p80), 100,
            np.where((arr >= p20) & (arr < p40),   70,
            np.where(arr > p80,                    70,
                                                   30)))
    return np.where(np.isnan(arr), np.nan, score.astype(float))


def score_water_distance(arr: np.ndarray) -> np.ndarray:
    """수계 거리(m) → 점수 (Gyucha et al. 2011, doi:10.1002/gea.20348)"""
    score = np.where((arr >= 50) & (arr <= 300),  100,
            np.where((arr > 300) & (arr <= 600),    80,
            np.where(arr < 50,                      40,
            np.where((arr > 600) & (arr <= 1500),   55,
                                                    25))))
    return np.where(np.isnan(arr), np.nan, score.astype(float))


def compute_composite(
    layers: dict[str, np.ndarray],
    weights: dict[str, float],
    bonus: np.ndarray | None = None,
) -> np.ndarray:
    """가중 합산 복합 점수 계산."""
    first_key = next(iter(layers))
    composite = np.zeros_like(layers[first_key], dtype=float)
    mask = np.zeros_like(composite, dtype=bool)

    for var_name, weight in weights.items():
        arr = layers[var_name]
        composite += weight * arr
        mask |= np.isnan(arr)

    if bonus is not None:
        composite += bonus

    composite = np.clip(composite, 0, 100)
    composite[mask] = np.nan
    return composite
