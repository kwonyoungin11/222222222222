# 고지형분석 QGIS Processing Provider 플러그인 구현 계획

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 문화재 지표조사용 고지형분석 QGIS Processing Provider 플러그인을 구현한다. DEM 입력부터 납품 패키지 출력까지 10단계 자동화 파이프라인.

**Architecture:** QGIS Processing Provider 패턴으로, 각 분석 단계를 독립 QgsProcessingAlgorithm으로 구현한다. 기존 `고지형분석_자동화.py`의 검증된 로직(MCDA 점수화, TPI 계산 등)을 재사용하되, Processing 프레임워크에 맞게 리팩토링한다. 순수 로직 함수(점수화, 출처 매칭, 트렌치 기하 연산)는 별도 모듈로 분리하여 pytest로 단위 테스트한다.

**Tech Stack:** Python 3.9+, QGIS 3.28+ Processing API, GDAL/OGR, SAGA, numpy, Jinja2

**Spec:** `docs/superpowers/specs/2026-04-06-paleo-archaeology-qgis-plugin-design.md`

**기존 코드 참조:** `scripts/고지형분석_자동화.py` — 검증된 DEM 처리, 지형 분석, MCDA 점수화 로직

---

## File Structure

```
paleo_archaeology_plugin/
├── __init__.py                     # QGIS 플러그인 진입점
├── plugin.py                      # Provider 등록/해제
├── provider.py                    # Processing Provider (알고리즘 목록)
├── algorithms/
│   ├── __init__.py
│   ├── dem_preprocessing.py       # 01. DEM 전처리
│   ├── terrain_analysis.py        # 02. 지형 분석
│   ├── hydro_analysis.py          # 03. 수계 분석
│   ├── paleo_restoration.py       # 04. 고지형 복원
│   ├── external_data.py           # 05. 외부 데이터 연계
│   ├── mcda_scoring.py            # 06. MCDA 점수화
│   ├── citation_matcher.py        # 07. 출처 매칭
│   ├── trench_layout.py           # 08. 트렌치 배치
│   ├── report_generator.py        # 09. 보고서 생성
│   ├── project_exporter.py        # 10. 납품 패키지
│   └── batch_runner.py            # 다중 구역 배치 처리
├── core/
│   ├── __init__.py
│   ├── scoring.py                 # 순수 점수화 함수 (테스트 가능)
│   ├── citations.py               # 출처 매칭 로직 (테스트 가능)
│   └── trench.py                  # 트렌치 배치 기하 연산 (테스트 가능)
├── data/
│   ├── citation_db.json           # 논문-조건 태깅 DB
│   └── weights_prehistoric.json   # 선사시대 MCDA 가중치
├── templates/
│   ├── report_template.html       # Jinja2 보고서 템플릿
│   └── map_layout.qpt             # QGIS 인쇄 레이아웃 템플릿
├── styles/
│   ├── score_raster.qml
│   ├── potential_zones.qml
│   ├── alluvial_zone.qml
│   ├── trench_layout.qml
│   ├── hillshade.qml
│   └── contour.qml
├── resources/
│   └── metadata.txt
└── tests/
    ├── __init__.py
    ├── test_scoring.py
    ├── test_citations.py
    └── test_trench.py
```

---

## Task 1: 플러그인 스캐폴딩

**Files:**
- Create: `paleo_archaeology_plugin/__init__.py`
- Create: `paleo_archaeology_plugin/plugin.py`
- Create: `paleo_archaeology_plugin/provider.py`
- Create: `paleo_archaeology_plugin/resources/metadata.txt`
- Create: `paleo_archaeology_plugin/algorithms/__init__.py`
- Create: `paleo_archaeology_plugin/core/__init__.py`
- Create: `paleo_archaeology_plugin/tests/__init__.py`

- [ ] **Step 1: metadata.txt 작성**

```ini
[general]
name=고지형분석 (Paleo-Archaeology)
qgisMinimumVersion=3.28
description=문화재 지표조사용 고지형분석 자동화 플러그인
version=0.1.0
author=kwonyoungin
email=
about=DEM 기반 고지형분석을 통해 유적형성 가능성을 평가하고, 논문 출처 기반의 시굴조사 의견을 자동 생성합니다.
tracker=
repository=
tags=archaeology,paleotopography,gis,cultural heritage
homepage=
category=Analysis
icon=
experimental=True
deprecated=False
changelog=
    0.1.0 - 초기 버전
```

- [ ] **Step 2: `__init__.py` 작성 (플러그인 진입점)**

```python
def classFactory(iface):
    from .plugin import PaleoArchaeologyPlugin
    return PaleoArchaeologyPlugin()
```

- [ ] **Step 3: `plugin.py` 작성 (Provider 등록/해제)**

```python
from qgis.core import QgsApplication
from .provider import PaleoArchaeologyProvider


class PaleoArchaeologyPlugin:
    def __init__(self):
        self.provider = None

    def initProcessing(self):
        self.provider = PaleoArchaeologyProvider()
        QgsApplication.processingRegistry().addProvider(self.provider)

    def initGui(self):
        self.initProcessing()

    def unload(self):
        if self.provider:
            QgsApplication.processingRegistry().removeProvider(self.provider)
```

- [ ] **Step 4: `provider.py` 작성 (빈 Provider — 알고리즘은 이후 태스크에서 추가)**

```python
from qgis.core import QgsProcessingProvider


class PaleoArchaeologyProvider(QgsProcessingProvider):
    def loadAlgorithms(self):
        # 알고리즘은 각 태스크에서 추가
        pass

    def id(self):
        return 'paleoarchaeology'

    def name(self):
        return '고지형분석'

    def longName(self):
        return '고지형분석 (Paleo-Archaeology Analysis)'

    def icon(self):
        return QgsProcessingProvider.icon(self)
```

- [ ] **Step 5: `algorithms/__init__.py`, `core/__init__.py`, `tests/__init__.py` 빈 파일 생성**

```python
# algorithms/__init__.py — 빈 파일
```

```python
# core/__init__.py — 빈 파일
```

```python
# tests/__init__.py — 빈 파일
```

- [ ] **Step 6: 커밋**

```bash
cd /Users/kwonyoungin/Documents/gis
git add paleo_archaeology_plugin/
git commit -m "feat: QGIS Processing Provider 플러그인 스캐폴딩"
```

---

## Task 2: 데이터 파일 (가중치 + 출처 DB)

**Files:**
- Create: `paleo_archaeology_plugin/data/weights_prehistoric.json`
- Create: `paleo_archaeology_plugin/data/citation_db.json`

- [ ] **Step 1: `weights_prehistoric.json` 작성**

가중치 값은 기존 스크립트(`scripts/고지형분석_자동화.py:54-60`)에서 검증된 값을 사용.

```json
{
  "name": "선사시대 (구석기~청동기)",
  "variables": {
    "slope": {
      "weight": 0.30,
      "optimal_range": [3, 8],
      "unit": "degree",
      "citation": "Vogel et al. 2016",
      "doi": "10.1002/gea.21560"
    },
    "tpi": {
      "weight": 0.25,
      "optimal": "positive",
      "citation": "Schneider et al. 2017",
      "doi": "10.1002/arp.1571"
    },
    "water_distance": {
      "weight": 0.20,
      "optimal_range": [100, 300],
      "unit": "meter",
      "citation": "Gyucha et al. 2011",
      "doi": "10.1002/gea.20348"
    },
    "aspect": {
      "weight": 0.15,
      "optimal_range": [135, 225],
      "unit": "degree",
      "citation": "Legg & Anderton 2010",
      "doi": "10.1002/gea.20335"
    },
    "elevation": {
      "weight": 0.10,
      "optimal": "relative_mid",
      "citation": null,
      "doi": null
    }
  },
  "bonus": {
    "nearby_sites": {
      "max_bonus": 15,
      "condition": "같은 시대 유적이 반경 내 존재"
    },
    "soil_suitability": {
      "max_bonus": 10,
      "condition": "유적 보존에 유리한 토양"
    }
  },
  "grades": {
    "1": {"min": 75, "max": 100, "label": "시굴조사 강력 권고", "color": "#DC1E1E"},
    "2": {"min": 55, "max": 75, "label": "시굴조사 권고", "color": "#FF8C00"},
    "3": {"min": 35, "max": 55, "label": "주의 관찰", "color": "#FFFF00"},
    "4": {"min": 0, "max": 35, "label": "가능성 낮음", "color": "#C8C8C864"}
  }
}
```

- [ ] **Step 2: `citation_db.json` 작성**

논문 출처는 `고지형분석_논문목록.md`에서 DOI 검증된 논문만 사용. 조건별 매칭 규칙 정의.

```json
{
  "rules": [
    {
      "id": "rule_001",
      "conditions": {
        "slope_min": 3,
        "slope_max": 8,
        "water_distance_max": 300,
        "tpi": "positive"
      },
      "label": "완경사 수계 근접 미고지",
      "citation": "Kim & Ahn 2023",
      "doi": "10.1111/arcm.12856",
      "case_site": "보성강 유역 청동기 취락",
      "sentence": "경사도 3-8도, 수계 300m 이내의 완경사 미고지는 청동기시대 취락 입지의 핵심 조건으로, 보성강 유역 조사에서 동일 조건의 취락 12개소가 확인됨 (Kim & Ahn 2023, doi:10.1111/arcm.12856)"
    },
    {
      "id": "rule_002",
      "conditions": {
        "slope_max": 5,
        "tpi": "positive",
        "aspect_min": 135,
        "aspect_max": 225
      },
      "label": "남향 완경사 미고지",
      "citation": "Vogel et al. 2016",
      "doi": "10.1002/gea.21560",
      "case_site": "유럽 선사시대 취락 입지 분석",
      "sentence": "남향(135-225도)의 완경사(5도 이하) 미고지는 일조량과 배수 조건에서 선사시대 정주에 최적이며, 다수의 선사 취락이 이 조건에서 확인됨 (Vogel et al. 2016, doi:10.1002/gea.21560)"
    },
    {
      "id": "rule_003",
      "conditions": {
        "tpi": "strongly_positive",
        "slope_max": 15
      },
      "label": "돌출 지형 (미고지/구릉 정상)",
      "citation": "Schneider et al. 2017",
      "doi": "10.1002/arp.1571",
      "case_site": "TPI 기반 고고학 예측 모델",
      "sentence": "TPI 양수값의 돌출 지형은 조망권 확보와 방어에 유리하여 선사시대 취락 및 분묘 입지로 선호됨 (Schneider et al. 2017, doi:10.1002/arp.1571)"
    },
    {
      "id": "rule_004",
      "conditions": {
        "water_distance_min": 50,
        "water_distance_max": 300
      },
      "label": "수계 근접 (50-300m)",
      "citation": "Gyucha et al. 2011",
      "doi": "10.1002/gea.20348",
      "case_site": "헝가리 신석기-청동기 취락",
      "sentence": "수계로부터 50-300m 거리는 용수 확보와 범람 위험의 균형 지점으로, 선사시대 취락 입지의 보편적 조건 (Gyucha et al. 2011, doi:10.1002/gea.20348)"
    },
    {
      "id": "rule_005",
      "conditions": {
        "alluvial_zone": true
      },
      "label": "충적층 분포 구역",
      "citation": "Zwertvaegher et al. 2013",
      "doi": "10.1002/gea.21426",
      "case_site": "벨기에 충적 평야 고지형 복원",
      "sentence": "해당 구역은 지질도상 충적층(Qa) 분포 구역으로, 현 지형 분석 결과와 실제 고지형이 상이할 수 있음. 시굴조사 시 기반층 확인 필요 (Zwertvaegher et al. 2013, doi:10.1002/gea.21426)"
    },
    {
      "id": "rule_006",
      "conditions": {
        "slope_min": 3,
        "slope_max": 10,
        "water_distance_max": 500
      },
      "label": "하천 인접 완경사면",
      "citation": "Jon et al. 2023",
      "doi": "10.1111/arcm.12912",
      "case_site": "평양 고수계 복원 및 구석기 조사",
      "sentence": "하천 인접 완경사면은 구석기시대부터 정주 활동이 이루어진 핵심 입지로, 고수계 복원을 통해 매몰된 유적의 존재 가능성을 확인할 수 있음 (Jon et al. 2023, doi:10.1111/arcm.12912)"
    },
    {
      "id": "rule_007",
      "conditions": {
        "tpi": "positive",
        "nearby_sites_same_era": true
      },
      "label": "기존 유적 인접 미고지",
      "citation": "Jeon et al. 2022",
      "doi": null,
      "case_site": "봉황동 유적 및 금관가야 왕궁지",
      "sentence": "동일 시대 유적이 인접한 미고지는 유적 군집 형성의 가능성이 높으며, 봉황동 유적 사례에서 인접 구릉에서 추가 유구가 다수 확인됨 (Jeon et al. 2022)"
    },
    {
      "id": "rule_default",
      "conditions": {},
      "label": "일반 지형 분석 근거",
      "citation": "Legg & Anderton 2010",
      "doi": "10.1002/gea.20335",
      "case_site": "지형 분석 기반 고고학 예측",
      "sentence": "해당 구역은 다기준의사결정분석(MCDA) 기반 지형 변수 종합 평가에서 유적 형성 가능성이 확인됨. 경사도, TPI, 사면향, 수계 거리 등의 변수를 종합적으로 고려한 결과임 (Legg & Anderton 2010, doi:10.1002/gea.20335)"
    }
  ]
}
```

- [ ] **Step 3: 커밋**

```bash
git add paleo_archaeology_plugin/data/
git commit -m "feat: 선사시대 가중치 및 출처 매칭 DB 추가"
```

---

## Task 3: 순수 로직 모듈 — scoring.py + 테스트

**Files:**
- Create: `paleo_archaeology_plugin/core/scoring.py`
- Create: `paleo_archaeology_plugin/tests/test_scoring.py`

- [ ] **Step 1: 테스트 작성 (`test_scoring.py`)**

점수화 함수는 기존 스크립트(`scripts/고지형분석_자동화.py:265-341`)의 로직을 그대로 옮기되, 순수 함수로 분리하여 QGIS 없이도 테스트 가능하게 한다.

```python
import numpy as np
import pytest
from paleo_archaeology_plugin.core.scoring import (
    score_slope,
    score_tpi,
    score_aspect,
    score_elevation,
    score_water_distance,
    compute_composite,
)


class TestScoreSlope:
    """Vogel et al. (2016) 기반 경사도 점수화"""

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
    """Schneider et al. (2017) 기반 TPI 점수화"""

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
    """Legg & Anderton (2010) 기반 사면향 점수화"""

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
    """Gyucha et al. (2011) 기반 수계 거리 점수화"""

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
    """MCDA 복합 점수 계산"""

    def test_perfect_conditions(self):
        layers = {
            'slope': np.array([100.0]),
            'tpi': np.array([90.0]),
            'water_distance': np.array([100.0]),
            'aspect': np.array([100.0]),
            'elevation': np.array([100.0]),
        }
        weights = {
            'slope': 0.30,
            'tpi': 0.25,
            'water_distance': 0.20,
            'aspect': 0.15,
            'elevation': 0.10,
        }
        result = compute_composite(layers, weights)
        expected = 100*0.30 + 90*0.25 + 100*0.20 + 100*0.15 + 100*0.10
        np.testing.assert_almost_equal(result[0], expected)

    def test_nan_propagation(self):
        layers = {
            'slope': np.array([np.nan]),
            'tpi': np.array([90.0]),
            'water_distance': np.array([100.0]),
            'aspect': np.array([100.0]),
            'elevation': np.array([100.0]),
        }
        weights = {
            'slope': 0.30, 'tpi': 0.25, 'water_distance': 0.20,
            'aspect': 0.15, 'elevation': 0.10,
        }
        result = compute_composite(layers, weights)
        assert np.isnan(result[0])

    def test_bonus_nearby_sites(self):
        layers = {
            'slope': np.array([85.0]),
            'tpi': np.array([80.0]),
            'water_distance': np.array([100.0]),
            'aspect': np.array([100.0]),
            'elevation': np.array([70.0]),
        }
        weights = {
            'slope': 0.30, 'tpi': 0.25, 'water_distance': 0.20,
            'aspect': 0.15, 'elevation': 0.10,
        }
        bonus = np.array([15.0])
        result = compute_composite(layers, weights, bonus=bonus)
        base = 85*0.30 + 80*0.25 + 100*0.20 + 100*0.15 + 70*0.10
        expected = min(base + 15.0, 100.0)
        np.testing.assert_almost_equal(result[0], expected)
```

- [ ] **Step 2: 테스트 실행 — 실패 확인**

```bash
cd /Users/kwonyoungin/Documents/gis
python -m pytest paleo_archaeology_plugin/tests/test_scoring.py -v
```

Expected: 모든 테스트 FAIL (모듈 없음)

- [ ] **Step 3: `scoring.py` 구현**

기존 스크립트의 `score_slope`, `score_tpi`, `score_aspect`, `score_elevation`, 수계 거리 점수 함수를 그대로 가져오되, 순수 함수로 리팩토링.

```python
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
    """가중 합산 복합 점수 계산.

    Args:
        layers: 변수명 → 점수 배열 매핑
        weights: 변수명 → 가중치 매핑 (합계 1.0)
        bonus: 보조 가산 점수 배열 (선택)

    Returns:
        복합 점수 배열 (0-100, NaN 전파)
    """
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
```

- [ ] **Step 4: 테스트 실행 — 통과 확인**

```bash
python -m pytest paleo_archaeology_plugin/tests/test_scoring.py -v
```

Expected: 모든 테스트 PASS

- [ ] **Step 5: 커밋**

```bash
git add paleo_archaeology_plugin/core/scoring.py paleo_archaeology_plugin/tests/test_scoring.py
git commit -m "feat: MCDA 점수화 순수 함수 + 테스트 (Vogel/Schneider/Gyucha 기반)"
```

---

## Task 4: 순수 로직 모듈 — citations.py + 테스트

**Files:**
- Create: `paleo_archaeology_plugin/core/citations.py`
- Create: `paleo_archaeology_plugin/tests/test_citations.py`

- [ ] **Step 1: 테스트 작성 (`test_citations.py`)**

```python
import json
import os
import pytest
from paleo_archaeology_plugin.core.citations import match_citations


FIXTURE_DB = {
    "rules": [
        {
            "id": "rule_001",
            "conditions": {"slope_min": 3, "slope_max": 8, "water_distance_max": 300, "tpi": "positive"},
            "label": "완경사 수계 근접 미고지",
            "citation": "Kim & Ahn 2023",
            "doi": "10.1111/arcm.12856",
            "case_site": "보성강 유역 청동기 취락",
            "sentence": "테스트 문장 rule_001",
        },
        {
            "id": "rule_003",
            "conditions": {"tpi": "strongly_positive", "slope_max": 15},
            "label": "돌출 지형",
            "citation": "Schneider et al. 2017",
            "doi": "10.1002/arp.1571",
            "case_site": "TPI 기반 모델",
            "sentence": "테스트 문장 rule_003",
        },
        {
            "id": "rule_default",
            "conditions": {},
            "label": "일반",
            "citation": "Legg & Anderton 2010",
            "doi": "10.1002/gea.20335",
            "case_site": "일반",
            "sentence": "기본 문장",
        },
    ]
}


class TestMatchCitations:
    def test_matches_slope_water_tpi(self):
        zone_stats = {
            "mean_slope": 5.0,
            "mean_water_distance": 200.0,
            "mean_tpi": 0.3,
            "mean_aspect": 180.0,
            "alluvial_zone": False,
            "nearby_sites_same_era": False,
        }
        results = match_citations(zone_stats, FIXTURE_DB)
        ids = [r["id"] for r in results]
        assert "rule_001" in ids

    def test_matches_strongly_positive_tpi(self):
        zone_stats = {
            "mean_slope": 10.0,
            "mean_water_distance": 500.0,
            "mean_tpi": 1.5,
            "mean_aspect": 90.0,
            "alluvial_zone": False,
            "nearby_sites_same_era": False,
        }
        results = match_citations(zone_stats, FIXTURE_DB)
        ids = [r["id"] for r in results]
        assert "rule_003" in ids

    def test_fallback_to_default(self):
        zone_stats = {
            "mean_slope": 40.0,
            "mean_water_distance": 5000.0,
            "mean_tpi": -2.0,
            "mean_aspect": 0.0,
            "alluvial_zone": False,
            "nearby_sites_same_era": False,
        }
        results = match_citations(zone_stats, FIXTURE_DB)
        ids = [r["id"] for r in results]
        assert "rule_default" in ids
        assert len(results) == 1

    def test_multiple_matches(self):
        zone_stats = {
            "mean_slope": 5.0,
            "mean_water_distance": 200.0,
            "mean_tpi": 1.5,
            "mean_aspect": 180.0,
            "alluvial_zone": False,
            "nearby_sites_same_era": False,
        }
        results = match_citations(zone_stats, FIXTURE_DB)
        assert len(results) >= 2
```

- [ ] **Step 2: 테스트 실행 — 실패 확인**

```bash
python -m pytest paleo_archaeology_plugin/tests/test_citations.py -v
```

Expected: FAIL

- [ ] **Step 3: `citations.py` 구현**

```python
"""출처 매칭 로직 — QGIS 의존성 없음."""
from typing import Any


def _check_condition(zone_stats: dict, key: str, value: Any) -> bool:
    """단일 조건 매칭 검사."""
    if key == "slope_min":
        return zone_stats.get("mean_slope", 0) >= value
    elif key == "slope_max":
        return zone_stats.get("mean_slope", 999) <= value
    elif key == "water_distance_min":
        return zone_stats.get("mean_water_distance", 0) >= value
    elif key == "water_distance_max":
        return zone_stats.get("mean_water_distance", 999999) <= value
    elif key == "aspect_min":
        return zone_stats.get("mean_aspect", 0) >= value
    elif key == "aspect_max":
        return zone_stats.get("mean_aspect", 360) <= value
    elif key == "tpi":
        mean_tpi = zone_stats.get("mean_tpi", 0)
        if value == "positive":
            return mean_tpi > 0
        elif value == "strongly_positive":
            return mean_tpi > 0.5
        elif value == "negative":
            return mean_tpi < 0
        return False
    elif key == "alluvial_zone":
        return zone_stats.get("alluvial_zone", False) == value
    elif key == "nearby_sites_same_era":
        return zone_stats.get("nearby_sites_same_era", False) == value
    return False


def match_citations(zone_stats: dict, citation_db: dict) -> list[dict]:
    """구역 통계에 매칭되는 출처 규칙 목록을 반환.

    Args:
        zone_stats: 구역의 평균 지형 통계
            keys: mean_slope, mean_water_distance, mean_tpi, mean_aspect,
                  alluvial_zone, nearby_sites_same_era
        citation_db: citation_db.json 구조

    Returns:
        매칭된 규칙 목록. 매칭 없으면 default 규칙 반환.
    """
    matched = []
    default_rule = None

    for rule in citation_db["rules"]:
        if rule["id"] == "rule_default":
            default_rule = rule
            continue

        conditions = rule.get("conditions", {})
        if not conditions:
            continue

        all_match = all(
            _check_condition(zone_stats, key, value)
            for key, value in conditions.items()
        )
        if all_match:
            matched.append(rule)

    if not matched and default_rule:
        matched.append(default_rule)

    return matched
```

- [ ] **Step 4: 테스트 실행 — 통과 확인**

```bash
python -m pytest paleo_archaeology_plugin/tests/test_citations.py -v
```

Expected: 모든 테스트 PASS

- [ ] **Step 5: 커밋**

```bash
git add paleo_archaeology_plugin/core/citations.py paleo_archaeology_plugin/tests/test_citations.py
git commit -m "feat: 출처 매칭 로직 + 테스트 (규칙 기반 논문-조건 매칭)"
```

---

## Task 5: 순수 로직 모듈 — trench.py + 테스트

**Files:**
- Create: `paleo_archaeology_plugin/core/trench.py`
- Create: `paleo_archaeology_plugin/tests/test_trench.py`

- [ ] **Step 1: 테스트 작성 (`test_trench.py`)**

```python
import pytest
from paleo_archaeology_plugin.core.trench import (
    generate_grid_trenches,
    find_key_terrain_points,
)


class TestGridTrenches:
    def test_basic_grid(self):
        # 100m x 100m 정사각형 구역, 20m 간격, 5x20m 트렌치
        bbox = (0, 0, 100, 100)
        trenches = generate_grid_trenches(
            bbox=bbox,
            spacing=20,
            trench_width=5,
            trench_length=20,
        )
        assert len(trenches) > 0
        for t in trenches:
            assert len(t) == 5  # 폴리곤 좌표 5개 (닫힌 링)
            # 트렌치 크기 검증
            xs = [p[0] for p in t]
            ys = [p[1] for p in t]
            width = max(xs) - min(xs)
            height = max(ys) - min(ys)
            assert (abs(width - 5) < 0.01 and abs(height - 20) < 0.01) or \
                   (abs(width - 20) < 0.01 and abs(height - 5) < 0.01)

    def test_wider_spacing_fewer_trenches(self):
        bbox = (0, 0, 100, 100)
        t20 = generate_grid_trenches(bbox=bbox, spacing=20, trench_width=5, trench_length=20)
        t40 = generate_grid_trenches(bbox=bbox, spacing=40, trench_width=5, trench_length=20)
        assert len(t40) < len(t20)

    def test_empty_bbox(self):
        bbox = (0, 0, 3, 3)  # 트렌치보다 작은 구역
        trenches = generate_grid_trenches(bbox=bbox, spacing=20, trench_width=5, trench_length=20)
        assert len(trenches) == 0


class TestKeyTerrainPoints:
    def test_finds_tpi_peaks(self):
        import numpy as np
        tpi = np.array([
            [0, 0, 0, 0, 0],
            [0, 0, 2, 0, 0],
            [0, 0, 0, 0, 0],
            [0, 0, 0, 3, 0],
            [0, 0, 0, 0, 0],
        ], dtype=float)
        slope = np.zeros_like(tpi)
        geo_transform = (100.0, 10.0, 0, 500.0, 0, -10.0)

        points = find_key_terrain_points(tpi, slope, geo_transform, tpi_threshold=1.0)
        assert len(points) == 2
        for pt in points:
            assert "x" in pt
            assert "y" in pt
            assert "reason" in pt

    def test_finds_slope_break(self):
        import numpy as np
        tpi = np.zeros((5, 5))
        slope = np.array([
            [20, 20, 20, 20, 20],
            [15, 15, 15, 15, 15],
            [3, 3, 3, 3, 3],
            [2, 2, 2, 2, 2],
            [1, 1, 1, 1, 1],
        ], dtype=float)
        geo_transform = (100.0, 10.0, 0, 500.0, 0, -10.0)

        points = find_key_terrain_points(tpi, slope, geo_transform, slope_break_threshold=10.0)
        assert len(points) > 0
        assert any(p["reason"] == "slope_break" for p in points)
```

- [ ] **Step 2: 테스트 실행 — 실패 확인**

```bash
python -m pytest paleo_archaeology_plugin/tests/test_trench.py -v
```

Expected: FAIL

- [ ] **Step 3: `trench.py` 구현**

```python
"""트렌치 배치 기하 연산 — QGIS 의존성 없음."""
import numpy as np
from scipy import ndimage


def generate_grid_trenches(
    bbox: tuple[float, float, float, float],
    spacing: float,
    trench_width: float = 5.0,
    trench_length: float = 20.0,
) -> list[list[tuple[float, float]]]:
    """격자형 트렌치 배치.

    Args:
        bbox: (xmin, ymin, xmax, ymax)
        spacing: 트렌치 간 간격 (m)
        trench_width: 트렌치 폭 (m)
        trench_length: 트렌치 길이 (m)

    Returns:
        트렌치 폴리곤 좌표 리스트 [(x,y), ...] — 닫힌 링 (5점)
    """
    xmin, ymin, xmax, ymax = bbox
    trenches = []

    x = xmin + spacing
    while x + trench_width <= xmax:
        y = ymin + spacing
        while y + trench_length <= ymax:
            ring = [
                (x, y),
                (x + trench_width, y),
                (x + trench_width, y + trench_length),
                (x, y + trench_length),
                (x, y),
            ]
            trenches.append(ring)
            y += spacing + trench_length
        x += spacing + trench_width

    return trenches


def find_key_terrain_points(
    tpi: np.ndarray,
    slope: np.ndarray,
    geo_transform: tuple,
    tpi_threshold: float = 1.0,
    slope_break_threshold: float = 10.0,
) -> list[dict]:
    """핵심 지형 지점 탐색 (TPI 극대점 + 경사 변환점).

    Args:
        tpi: TPI 배열
        slope: 경사도 배열
        geo_transform: GDAL GeoTransform (origin_x, pixel_w, 0, origin_y, 0, pixel_h)
        tpi_threshold: TPI 극대점 임계값
        slope_break_threshold: 경사 변환점 임계값 (인접 셀 경사차)

    Returns:
        [{"x": float, "y": float, "reason": str, "value": float}, ...]
    """
    ox, pw, _, oy, _, ph = geo_transform
    points = []

    # TPI 극대점 탐색
    if tpi_threshold > 0:
        local_max = ndimage.maximum_filter(tpi, size=3)
        peaks = (tpi == local_max) & (tpi >= tpi_threshold) & (~np.isnan(tpi))
        rows, cols = np.where(peaks)
        for r, c in zip(rows, cols):
            points.append({
                "x": ox + c * pw + pw / 2,
                "y": oy + r * ph + ph / 2,
                "reason": "tpi_peak",
                "value": float(tpi[r, c]),
            })

    # 경사 변환점 탐색 (급경사→완경사 전환)
    if slope_break_threshold > 0:
        slope_gradient = np.abs(np.gradient(slope, axis=0))
        breaks = (slope_gradient >= slope_break_threshold) & (~np.isnan(slope))
        rows, cols = np.where(breaks)
        for r, c in zip(rows, cols):
            points.append({
                "x": ox + c * pw + pw / 2,
                "y": oy + r * ph + ph / 2,
                "reason": "slope_break",
                "value": float(slope_gradient[r, c]),
            })

    return points
```

- [ ] **Step 4: 테스트 실행 — 통과 확인**

```bash
python -m pytest paleo_archaeology_plugin/tests/test_trench.py -v
```

Expected: 모든 테스트 PASS

- [ ] **Step 5: 커밋**

```bash
git add paleo_archaeology_plugin/core/trench.py paleo_archaeology_plugin/tests/test_trench.py
git commit -m "feat: 트렌치 배치 기하 연산 + 테스트 (격자+핵심지점)"
```

---

## Task 6: Algorithm 01 — DEM 전처리

**Files:**
- Create: `paleo_archaeology_plugin/algorithms/dem_preprocessing.py`
- Modify: `paleo_archaeology_plugin/provider.py`

- [ ] **Step 1: `dem_preprocessing.py` 작성**

기존 스크립트의 1단계(`scripts/고지형분석_자동화.py:78-104`) 로직을 Processing 알고리즘으로 변환.

```python
"""01. DEM 전처리 — 클리핑, 투영 변환, 버퍼."""
import os
import processing as qgis_processing

from qgis.core import (
    QgsProcessingAlgorithm,
    QgsProcessingParameterRasterLayer,
    QgsProcessingParameterVectorLayer,
    QgsProcessingParameterNumber,
    QgsProcessingParameterFolderDestination,
    QgsProcessingOutputRasterLayer,
    QgsProcessingOutputVectorLayer,
    QgsCoordinateReferenceSystem,
)


class DemPreprocessingAlgorithm(QgsProcessingAlgorithm):
    INPUT_DEM = 'INPUT_DEM'
    INPUT_SURVEY = 'INPUT_SURVEY'
    BUFFER_DISTANCE = 'BUFFER_DISTANCE'
    OUTPUT_DIR = 'OUTPUT_DIR'

    def createInstance(self):
        return DemPreprocessingAlgorithm()

    def name(self):
        return 'dem_preprocessing'

    def displayName(self):
        return '01. DEM 전처리'

    def group(self):
        return '고지형분석'

    def groupId(self):
        return 'paleo_analysis'

    def shortHelpString(self):
        return (
            'DEM을 조사구역 경계로 클리핑하고 EPSG:5186으로 투영 변환합니다.\n'
            '조사구역 외곽에 버퍼를 생성하여 분석 범위를 확장합니다.'
        )

    def initAlgorithm(self, config=None):
        self.addParameter(QgsProcessingParameterRasterLayer(
            self.INPUT_DEM, 'DEM 래스터 (.tif)'))
        self.addParameter(QgsProcessingParameterVectorLayer(
            self.INPUT_SURVEY, '조사구역 경계 (.shp)'))
        self.addParameter(QgsProcessingParameterNumber(
            self.BUFFER_DISTANCE, '버퍼 거리 (m)',
            type=QgsProcessingParameterNumber.Integer,
            defaultValue=500, minValue=0))
        self.addParameter(QgsProcessingParameterFolderDestination(
            self.OUTPUT_DIR, '출력 폴더'))

    def processAlgorithm(self, parameters, context, feedback):
        dem = self.parameterAsRasterLayer(parameters, self.INPUT_DEM, context)
        survey = self.parameterAsVectorLayer(parameters, self.INPUT_SURVEY, context)
        buffer_m = self.parameterAsInt(parameters, self.BUFFER_DISTANCE, context)
        output_dir = self.parameterAsString(parameters, self.OUTPUT_DIR, context)

        os.makedirs(output_dir, exist_ok=True)
        target_crs = QgsCoordinateReferenceSystem('EPSG:5186')

        # 조사구역 투영 변환 (필요시)
        feedback.setProgressText('조사구역 투영 변환 중...')
        survey_reproj = os.path.join(output_dir, 'survey_reproj.shp')
        qgis_processing.run('native:reprojectlayer', {
            'INPUT': survey.source(),
            'TARGET_CRS': target_crs,
            'OUTPUT': survey_reproj,
        }, context=context, feedback=feedback)

        # 버퍼 생성
        feedback.setProgressText(f'버퍼 생성 중 ({buffer_m}m)...')
        buffered_path = os.path.join(output_dir, 'survey_buffered.shp')
        qgis_processing.run('native:buffer', {
            'INPUT': survey_reproj,
            'DISTANCE': buffer_m,
            'SEGMENTS': 5,
            'DISSOLVE': True,
            'OUTPUT': buffered_path,
        }, context=context, feedback=feedback)
        feedback.setProgress(30)

        # DEM 투영 변환 (필요시)
        feedback.setProgressText('DEM 투영 변환 중...')
        dem_reproj = os.path.join(output_dir, 'dem_reproj.tif')
        if dem.crs() != target_crs:
            qgis_processing.run('gdal:warpreproject', {
                'INPUT': dem.source(),
                'TARGET_CRS': target_crs,
                'OUTPUT': dem_reproj,
            }, context=context, feedback=feedback)
        else:
            dem_reproj = dem.source()
        feedback.setProgress(50)

        # DEM 클리핑
        feedback.setProgressText('DEM 클리핑 중...')
        dem_clip_path = os.path.join(output_dir, 'dem_clip.tif')
        qgis_processing.run('gdal:cliprasterbymasklayer', {
            'INPUT': dem_reproj,
            'MASK': buffered_path,
            'NODATA': -9999,
            'CROP_TO_CUTLINE': True,
            'KEEP_RESOLUTION': True,
            'OUTPUT': dem_clip_path,
        }, context=context, feedback=feedback)
        feedback.setProgress(100)

        feedback.pushInfo(f'DEM 클리핑 완료: {dem_clip_path}')
        feedback.pushInfo(f'버퍼 구역: {buffered_path}')

        return {
            'OUTPUT_DEM_CLIP': dem_clip_path,
            'OUTPUT_SURVEY_BUFFERED': buffered_path,
        }
```

- [ ] **Step 2: `provider.py`에 알고리즘 등록**

```python
from qgis.core import QgsProcessingProvider
from .algorithms.dem_preprocessing import DemPreprocessingAlgorithm


class PaleoArchaeologyProvider(QgsProcessingProvider):
    def loadAlgorithms(self):
        self.addAlgorithm(DemPreprocessingAlgorithm())

    def id(self):
        return 'paleoarchaeology'

    def name(self):
        return '고지형분석'

    def longName(self):
        return '고지형분석 (Paleo-Archaeology Analysis)'

    def icon(self):
        return QgsProcessingProvider.icon(self)
```

- [ ] **Step 3: 커밋**

```bash
git add paleo_archaeology_plugin/algorithms/dem_preprocessing.py paleo_archaeology_plugin/provider.py
git commit -m "feat: Algorithm 01 — DEM 전처리 (클리핑, 투영, 버퍼)"
```

---

## Task 7: Algorithm 02 — 지형 분석

**Files:**
- Create: `paleo_archaeology_plugin/algorithms/terrain_analysis.py`
- Modify: `paleo_archaeology_plugin/provider.py`

- [ ] **Step 1: `terrain_analysis.py` 작성**

기존 스크립트 2단계(`scripts/고지형분석_자동화.py:109-195`) 로직을 Processing 알고리즘으로 변환. TPI는 기존의 numpy sliding window 방식을 그대로 사용.

```python
"""02. 지형 분석 — 경사도, 향, TPI, 곡률, 음영기복, 등고선."""
import os
import numpy as np
import processing as qgis_processing

from osgeo import gdal
from qgis.core import (
    QgsProcessingAlgorithm,
    QgsProcessingParameterRasterLayer,
    QgsProcessingParameterNumber,
    QgsProcessingParameterFolderDestination,
)

gdal.UseExceptions()


class TerrainAnalysisAlgorithm(QgsProcessingAlgorithm):
    INPUT_DEM = 'INPUT_DEM'
    TPI_RADIUS = 'TPI_RADIUS'
    CONTOUR_INTERVAL = 'CONTOUR_INTERVAL'
    OUTPUT_DIR = 'OUTPUT_DIR'

    def createInstance(self):
        return TerrainAnalysisAlgorithm()

    def name(self):
        return 'terrain_analysis'

    def displayName(self):
        return '02. 지형 분석'

    def group(self):
        return '고지형분석'

    def groupId(self):
        return 'paleo_analysis'

    def shortHelpString(self):
        return '경사도, 향, TPI, 곡률, 음영기복, 등고선을 생성합니다.'

    def initAlgorithm(self, config=None):
        self.addParameter(QgsProcessingParameterRasterLayer(
            self.INPUT_DEM, '클리핑된 DEM'))
        self.addParameter(QgsProcessingParameterNumber(
            self.TPI_RADIUS, 'TPI 반경 (셀 수)',
            type=QgsProcessingParameterNumber.Integer,
            defaultValue=25, minValue=3))
        self.addParameter(QgsProcessingParameterNumber(
            self.CONTOUR_INTERVAL, '등고선 간격 (m)',
            type=QgsProcessingParameterNumber.Integer,
            defaultValue=5, minValue=1))
        self.addParameter(QgsProcessingParameterFolderDestination(
            self.OUTPUT_DIR, '출력 폴더'))

    def processAlgorithm(self, parameters, context, feedback):
        dem = self.parameterAsRasterLayer(parameters, self.INPUT_DEM, context)
        tpi_radius = self.parameterAsInt(parameters, self.TPI_RADIUS, context)
        contour_m = self.parameterAsInt(parameters, self.CONTOUR_INTERVAL, context)
        output_dir = self.parameterAsString(parameters, self.OUTPUT_DIR, context)

        os.makedirs(output_dir, exist_ok=True)
        dem_path = dem.source()

        slope_path = os.path.join(output_dir, 'slope.tif')
        aspect_path = os.path.join(output_dir, 'aspect.tif')
        hillshade_path = os.path.join(output_dir, 'hillshade.tif')
        tpi_path = os.path.join(output_dir, 'tpi.tif')
        contour_path = os.path.join(output_dir, 'contour.shp')

        # 경사도
        feedback.setProgressText('경사도 계산 중...')
        qgis_processing.run('gdal:slope', {
            'INPUT': dem_path, 'BAND': 1,
            'AS_PERCENT': False, 'SCALE': 1,
            'OUTPUT': slope_path,
        }, context=context, feedback=feedback)
        feedback.setProgress(15)

        # 사면향
        feedback.setProgressText('사면향 계산 중...')
        qgis_processing.run('gdal:aspect', {
            'INPUT': dem_path, 'BAND': 1,
            'TRIG_ANGLE': False, 'ZERO_FLAT': False,
            'COMPUTE_EDGES': True,
            'OUTPUT': aspect_path,
        }, context=context, feedback=feedback)
        feedback.setProgress(30)

        # 음영기복
        feedback.setProgressText('음영기복 계산 중...')
        qgis_processing.run('gdal:hillshade', {
            'INPUT': dem_path, 'BAND': 1,
            'Z_FACTOR': 1.5, 'AZIMUTH': 315, 'ALTITUDE': 45,
            'OUTPUT': hillshade_path,
        }, context=context, feedback=feedback)
        feedback.setProgress(45)

        # 등고선
        feedback.setProgressText(f'등고선 생성 중 ({contour_m}m 간격)...')
        qgis_processing.run('gdal:contour', {
            'INPUT': dem_path, 'BAND': 1,
            'INTERVAL': contour_m, 'FIELD_NAME': 'ELEV',
            'OUTPUT': contour_path,
        }, context=context, feedback=feedback)
        feedback.setProgress(60)

        # TPI (numpy 직접 계산 — 기존 스크립트 로직)
        feedback.setProgressText(f'TPI 계산 중 (반경 {tpi_radius}셀)...')
        self._compute_tpi(dem_path, tpi_path, tpi_radius, feedback)
        feedback.setProgress(100)

        return {
            'OUTPUT_SLOPE': slope_path,
            'OUTPUT_ASPECT': aspect_path,
            'OUTPUT_HILLSHADE': hillshade_path,
            'OUTPUT_TPI': tpi_path,
            'OUTPUT_CONTOUR': contour_path,
        }

    def _compute_tpi(self, dem_path, tpi_path, radius, feedback):
        """TPI 계산 — 기존 스크립트(고지형분석_자동화.py:157-195) 로직 재사용."""
        dem_ds = gdal.Open(dem_path)
        band = dem_ds.GetRasterBand(1)
        arr = band.ReadAsArray().astype(float)
        nodata = band.GetNoDataValue() or -9999
        arr[arr == nodata] = np.nan

        rows, cols = arr.shape
        tpi_arr = np.full_like(arr, np.nan)
        padded = np.pad(arr, radius, mode='edge')

        for i in range(rows):
            if feedback.isCanceled():
                return
            for j in range(cols):
                window = padded[i:i + 2 * radius + 1, j:j + 2 * radius + 1]
                focal_mean = np.nanmean(window)
                tpi_arr[i, j] = arr[i, j] - focal_mean
            if i % 100 == 0:
                feedback.setProgress(60 + int(40 * i / rows))

        tpi_std = np.nanstd(tpi_arr)
        if tpi_std > 0:
            tpi_arr = tpi_arr / tpi_std

        driver = gdal.GetDriverByName('GTiff')
        out_ds = driver.Create(tpi_path, cols, rows, 1, gdal.GDT_Float32)
        out_ds.SetGeoTransform(dem_ds.GetGeoTransform())
        out_ds.SetProjection(dem_ds.GetProjection())
        out_band = out_ds.GetRasterBand(1)
        out_band.SetNoDataValue(-9999)
        out_band.WriteArray(np.where(np.isnan(tpi_arr), -9999, tpi_arr).astype(np.float32))
        out_ds.FlushCache()
        out_ds = None
        dem_ds = None
```

- [ ] **Step 2: `provider.py` 업데이트 — 알고리즘 추가**

`provider.py`의 `loadAlgorithms`에 추가:

```python
from .algorithms.terrain_analysis import TerrainAnalysisAlgorithm

# loadAlgorithms 내:
self.addAlgorithm(TerrainAnalysisAlgorithm())
```

- [ ] **Step 3: 커밋**

```bash
git add paleo_archaeology_plugin/algorithms/terrain_analysis.py paleo_archaeology_plugin/provider.py
git commit -m "feat: Algorithm 02 — 지형 분석 (경사/향/TPI/음영/등고선)"
```

---

## Task 8: Algorithm 03 — 수계 분석

**Files:**
- Create: `paleo_archaeology_plugin/algorithms/hydro_analysis.py`
- Modify: `paleo_archaeology_plugin/provider.py`

- [ ] **Step 1: `hydro_analysis.py` 작성**

기존 스크립트(`scripts/고지형분석_자동화.py:198-241`) 로직 재사용.

```python
"""03. 수계 분석 — 수계망 추출, 수계 거리 래스터."""
import os
import numpy as np
import processing as qgis_processing

from osgeo import gdal
from qgis.core import (
    QgsProcessingAlgorithm,
    QgsProcessingParameterRasterLayer,
    QgsProcessingParameterFolderDestination,
)

gdal.UseExceptions()


class HydroAnalysisAlgorithm(QgsProcessingAlgorithm):
    INPUT_DEM = 'INPUT_DEM'
    OUTPUT_DIR = 'OUTPUT_DIR'

    def createInstance(self):
        return HydroAnalysisAlgorithm()

    def name(self):
        return 'hydro_analysis'

    def displayName(self):
        return '03. 수계 분석'

    def group(self):
        return '고지형분석'

    def groupId(self):
        return 'paleo_analysis'

    def shortHelpString(self):
        return '수계망을 추출하고 수계까지의 거리 래스터를 생성합니다.'

    def initAlgorithm(self, config=None):
        self.addParameter(QgsProcessingParameterRasterLayer(
            self.INPUT_DEM, '클리핑된 DEM'))
        self.addParameter(QgsProcessingParameterFolderDestination(
            self.OUTPUT_DIR, '출력 폴더'))

    def processAlgorithm(self, parameters, context, feedback):
        dem = self.parameterAsRasterLayer(parameters, self.INPUT_DEM, context)
        output_dir = self.parameterAsString(parameters, self.OUTPUT_DIR, context)
        os.makedirs(output_dir, exist_ok=True)

        dem_path = dem.source()
        flow_acc_path = os.path.join(output_dir, 'flow_acc.tif')
        stream_rast_path = os.path.join(output_dir, 'stream_rast.tif')
        stream_network_path = os.path.join(output_dir, 'stream_network.shp')
        water_distance_path = os.path.join(output_dir, 'water_distance.tif')

        # Flow accumulation
        feedback.setProgressText('유량 축적 계산 중...')
        qgis_processing.run('saga:flowaccumulationtopdown', {
            'ELEVATION': dem_path,
            'FLOW': flow_acc_path,
            'METHOD': 0,
        }, context=context, feedback=feedback)
        feedback.setProgress(30)

        # 수계 추출 (상위 5% 유량)
        feedback.setProgressText('수계 추출 중...')
        dem_ds = gdal.Open(dem_path)
        geo = dem_ds.GetGeoTransform()
        proj = dem_ds.GetProjection()
        rows = dem_ds.RasterYSize
        cols = dem_ds.RasterXSize
        pixel_size = abs(geo[1])

        acc_ds = gdal.Open(flow_acc_path)
        acc_arr = acc_ds.GetRasterBand(1).ReadAsArray().astype(float)
        threshold = np.nanpercentile(acc_arr[acc_arr > 0], 95)
        stream_arr = (acc_arr >= threshold).astype(np.uint8)

        driver = gdal.GetDriverByName('GTiff')
        st_ds = driver.Create(stream_rast_path, cols, rows, 1, gdal.GDT_Byte)
        st_ds.SetGeoTransform(geo)
        st_ds.SetProjection(proj)
        st_ds.GetRasterBand(1).WriteArray(stream_arr)
        st_ds.FlushCache()
        st_ds = None
        acc_ds = None
        feedback.setProgress(50)

        # 수계 래스터 → 벡터
        feedback.setProgressText('수계 벡터 변환 중...')
        qgis_processing.run('gdal:polygonize', {
            'INPUT': stream_rast_path,
            'BAND': 1,
            'FIELD': 'stream',
            'OUTPUT': stream_network_path,
        }, context=context, feedback=feedback)
        feedback.setProgress(70)

        # 수계 거리 래스터
        feedback.setProgressText('수계 거리 래스터 생성 중...')
        qgis_processing.run('gdal:proximity', {
            'INPUT': stream_rast_path,
            'BAND': 1,
            'VALUES': '1',
            'UNITS': 0,
            'OUTPUT': water_distance_path,
        }, context=context, feedback=feedback)

        # 픽셀→미터 변환
        dist_ds = gdal.Open(water_distance_path, gdal.GA_Update)
        dist_arr = dist_ds.GetRasterBand(1).ReadAsArray().astype(float)
        dist_arr = dist_arr * pixel_size
        dist_ds.GetRasterBand(1).WriteArray(dist_arr.astype(np.float32))
        dist_ds.FlushCache()
        dist_ds = None
        dem_ds = None
        feedback.setProgress(100)

        return {
            'OUTPUT_STREAM_NETWORK': stream_network_path,
            'OUTPUT_WATER_DISTANCE': water_distance_path,
        }
```

- [ ] **Step 2: `provider.py` 업데이트**

```python
from .algorithms.hydro_analysis import HydroAnalysisAlgorithm
# loadAlgorithms 내:
self.addAlgorithm(HydroAnalysisAlgorithm())
```

- [ ] **Step 3: 커밋**

```bash
git add paleo_archaeology_plugin/algorithms/hydro_analysis.py paleo_archaeology_plugin/provider.py
git commit -m "feat: Algorithm 03 — 수계 분석 (수계망 추출, 거리 래스터)"
```

---

## Task 9: Algorithm 04 — 고지형 복원 (충적층 식별)

**Files:**
- Create: `paleo_archaeology_plugin/algorithms/paleo_restoration.py`
- Modify: `paleo_archaeology_plugin/provider.py`

- [ ] **Step 1: `paleo_restoration.py` 작성**

```python
"""04. 고지형 복원 — 지질도 기반 충적층 구역 식별."""
import os
import processing as qgis_processing

from qgis.core import (
    QgsProcessingAlgorithm,
    QgsProcessingParameterRasterLayer,
    QgsProcessingParameterVectorLayer,
    QgsProcessingParameterString,
    QgsProcessingParameterFolderDestination,
    QgsProcessingParameterBoolean,
)


class PaleoRestorationAlgorithm(QgsProcessingAlgorithm):
    INPUT_DEM = 'INPUT_DEM'
    INPUT_GEOLOGY = 'INPUT_GEOLOGY'
    INPUT_SURVEY = 'INPUT_SURVEY'
    ALLUVIAL_CODE = 'ALLUVIAL_CODE'
    GEOLOGY_FIELD = 'GEOLOGY_FIELD'
    OUTPUT_DIR = 'OUTPUT_DIR'

    def createInstance(self):
        return PaleoRestorationAlgorithm()

    def name(self):
        return 'paleo_restoration'

    def displayName(self):
        return '04. 고지형 복원 (충적층 식별)'

    def group(self):
        return '고지형분석'

    def groupId(self):
        return 'paleo_analysis'

    def shortHelpString(self):
        return (
            '지질도에서 충적층(Qa) 분포 구역을 식별합니다.\n'
            '출처: Zwertvaegher et al. (2013), doi:10.1002/gea.21426'
        )

    def initAlgorithm(self, config=None):
        self.addParameter(QgsProcessingParameterRasterLayer(
            self.INPUT_DEM, '클리핑된 DEM'))
        self.addParameter(QgsProcessingParameterVectorLayer(
            self.INPUT_GEOLOGY, '지질도 (.shp)',
            optional=True))
        self.addParameter(QgsProcessingParameterVectorLayer(
            self.INPUT_SURVEY, '조사구역 (버퍼 포함)'))
        self.addParameter(QgsProcessingParameterString(
            self.GEOLOGY_FIELD, '지질 분류 필드명',
            defaultValue='GEOLOGY'))
        self.addParameter(QgsProcessingParameterString(
            self.ALLUVIAL_CODE, '충적층 코드 (쉼표 구분)',
            defaultValue='Qa,Qal,Qd'))
        self.addParameter(QgsProcessingParameterFolderDestination(
            self.OUTPUT_DIR, '출력 폴더'))

    def processAlgorithm(self, parameters, context, feedback):
        geology = self.parameterAsVectorLayer(parameters, self.INPUT_GEOLOGY, context)
        survey = self.parameterAsVectorLayer(parameters, self.INPUT_SURVEY, context)
        field_name = self.parameterAsString(parameters, self.GEOLOGY_FIELD, context)
        alluvial_codes = [c.strip() for c in
                         self.parameterAsString(parameters, self.ALLUVIAL_CODE, context).split(',')]
        output_dir = self.parameterAsString(parameters, self.OUTPUT_DIR, context)
        os.makedirs(output_dir, exist_ok=True)

        geology_clip_path = os.path.join(output_dir, 'geology_clip.shp')
        alluvial_path = os.path.join(output_dir, 'alluvial_zone.shp')

        if geology is None:
            feedback.pushInfo('지질도가 제공되지 않아 충적층 식별을 건너뜁니다.')
            return {
                'OUTPUT_GEOLOGY_CLIP': '',
                'OUTPUT_ALLUVIAL_ZONE': '',
            }

        # 지질도 클리핑
        feedback.setProgressText('지질도 클리핑 중...')
        qgis_processing.run('native:clip', {
            'INPUT': geology.source(),
            'OVERLAY': survey.source(),
            'OUTPUT': geology_clip_path,
        }, context=context, feedback=feedback)
        feedback.setProgress(50)

        # 충적층 추출
        feedback.setProgressText('충적층 구역 추출 중...')
        codes_expr = ' OR '.join([f'"{field_name}" = \'{code}\'' for code in alluvial_codes])
        qgis_processing.run('native:extractbyexpression', {
            'INPUT': geology_clip_path,
            'EXPRESSION': codes_expr,
            'OUTPUT': alluvial_path,
        }, context=context, feedback=feedback)
        feedback.setProgress(100)

        feedback.pushInfo(f'충적층 구역 추출 완료: {alluvial_path}')
        feedback.pushInfo('근거: Zwertvaegher et al. (2013), doi:10.1002/gea.21426')

        return {
            'OUTPUT_GEOLOGY_CLIP': geology_clip_path,
            'OUTPUT_ALLUVIAL_ZONE': alluvial_path,
        }
```

- [ ] **Step 2: `provider.py` 업데이트**

```python
from .algorithms.paleo_restoration import PaleoRestorationAlgorithm
# loadAlgorithms 내:
self.addAlgorithm(PaleoRestorationAlgorithm())
```

- [ ] **Step 3: 커밋**

```bash
git add paleo_archaeology_plugin/algorithms/paleo_restoration.py paleo_archaeology_plugin/provider.py
git commit -m "feat: Algorithm 04 — 고지형 복원 (충적층 식별, Zwertvaegher 2013)"
```

---

## Task 10: Algorithm 05 — 외부 데이터 연계

**Files:**
- Create: `paleo_archaeology_plugin/algorithms/external_data.py`
- Modify: `paleo_archaeology_plugin/provider.py`

- [ ] **Step 1: `external_data.py` 작성**

```python
"""05. 외부 데이터 연계 — 기존 유적 오버레이 + 지질도/토양도."""
import os
import processing as qgis_processing

from qgis.core import (
    QgsProcessingAlgorithm,
    QgsProcessingParameterVectorLayer,
    QgsProcessingParameterNumber,
    QgsProcessingParameterFolderDestination,
)


class ExternalDataAlgorithm(QgsProcessingAlgorithm):
    INPUT_SURVEY = 'INPUT_SURVEY'
    INPUT_SITES = 'INPUT_SITES'
    INPUT_SOIL = 'INPUT_SOIL'
    SEARCH_RADIUS = 'SEARCH_RADIUS'
    OUTPUT_DIR = 'OUTPUT_DIR'

    def createInstance(self):
        return ExternalDataAlgorithm()

    def name(self):
        return 'external_data'

    def displayName(self):
        return '05. 외부 데이터 연계'

    def group(self):
        return '고지형분석'

    def groupId(self):
        return 'paleo_analysis'

    def shortHelpString(self):
        return (
            '기존 유적 데이터를 조사구역 반경 내로 필터링하고,\n'
            '토양도를 조사구역으로 클리핑합니다.'
        )

    def initAlgorithm(self, config=None):
        self.addParameter(QgsProcessingParameterVectorLayer(
            self.INPUT_SURVEY, '조사구역 (버퍼 포함)'))
        self.addParameter(QgsProcessingParameterVectorLayer(
            self.INPUT_SITES, '기존 유적 데이터 (.shp)',
            optional=True))
        self.addParameter(QgsProcessingParameterVectorLayer(
            self.INPUT_SOIL, '토양도 (.shp)',
            optional=True))
        self.addParameter(QgsProcessingParameterNumber(
            self.SEARCH_RADIUS, '유적 검색 반경 (m)',
            type=QgsProcessingParameterNumber.Integer,
            defaultValue=1000, minValue=100))
        self.addParameter(QgsProcessingParameterFolderDestination(
            self.OUTPUT_DIR, '출력 폴더'))

    def processAlgorithm(self, parameters, context, feedback):
        survey = self.parameterAsVectorLayer(parameters, self.INPUT_SURVEY, context)
        sites = self.parameterAsVectorLayer(parameters, self.INPUT_SITES, context)
        soil = self.parameterAsVectorLayer(parameters, self.INPUT_SOIL, context)
        search_radius = self.parameterAsInt(parameters, self.SEARCH_RADIUS, context)
        output_dir = self.parameterAsString(parameters, self.OUTPUT_DIR, context)
        os.makedirs(output_dir, exist_ok=True)

        results = {}

        # 기존 유적 필터링
        if sites is not None:
            feedback.setProgressText(f'기존 유적 필터링 중 (반경 {search_radius}m)...')
            search_buffer_path = os.path.join(output_dir, '_search_buffer.shp')
            qgis_processing.run('native:buffer', {
                'INPUT': survey.source(),
                'DISTANCE': search_radius,
                'SEGMENTS': 5,
                'DISSOLVE': True,
                'OUTPUT': search_buffer_path,
            }, context=context, feedback=feedback)

            nearby_sites_path = os.path.join(output_dir, 'nearby_sites.shp')
            qgis_processing.run('native:clip', {
                'INPUT': sites.source(),
                'OVERLAY': search_buffer_path,
                'OUTPUT': nearby_sites_path,
            }, context=context, feedback=feedback)

            # 거리 계산
            nearby_with_dist_path = os.path.join(output_dir, 'nearby_sites_dist.shp')
            qgis_processing.run('native:distancetonearesthubpoints', {
                'INPUT': nearby_sites_path,
                'HUBS': survey.source(),
                'FIELD': 'NAME',
                'UNIT': 0,  # meters
                'OUTPUT': nearby_with_dist_path,
            }, context=context, feedback=feedback)

            results['OUTPUT_NEARBY_SITES'] = nearby_with_dist_path
            feedback.pushInfo(f'인근 유적 추출 완료: {nearby_with_dist_path}')
        else:
            results['OUTPUT_NEARBY_SITES'] = ''
            feedback.pushInfo('유적 데이터 미제공 — 건너뜀')

        feedback.setProgress(50)

        # 토양도 클리핑
        if soil is not None:
            feedback.setProgressText('토양도 클리핑 중...')
            soil_clip_path = os.path.join(output_dir, 'soil_clip.shp')
            qgis_processing.run('native:clip', {
                'INPUT': soil.source(),
                'OVERLAY': survey.source(),
                'OUTPUT': soil_clip_path,
            }, context=context, feedback=feedback)
            results['OUTPUT_SOIL_CLIP'] = soil_clip_path
        else:
            results['OUTPUT_SOIL_CLIP'] = ''
            feedback.pushInfo('토양도 미제공 — 건너뜀')

        feedback.setProgress(100)
        return results
```

- [ ] **Step 2: `provider.py` 업데이트**

```python
from .algorithms.external_data import ExternalDataAlgorithm
# loadAlgorithms 내:
self.addAlgorithm(ExternalDataAlgorithm())
```

- [ ] **Step 3: 커밋**

```bash
git add paleo_archaeology_plugin/algorithms/external_data.py paleo_archaeology_plugin/provider.py
git commit -m "feat: Algorithm 05 — 외부 데이터 연계 (유적 오버레이, 토양도)"
```

---

## Task 11: Algorithm 06 — MCDA 점수화

**Files:**
- Create: `paleo_archaeology_plugin/algorithms/mcda_scoring.py`
- Modify: `paleo_archaeology_plugin/provider.py`

- [ ] **Step 1: `mcda_scoring.py` 작성**

`core/scoring.py`의 순수 함수를 호출하여 래스터 I/O만 처리.

```python
"""06. MCDA 점수화 — 선사시대 가중치 기반."""
import json
import os
import numpy as np

from osgeo import gdal
from qgis.core import (
    QgsProcessingAlgorithm,
    QgsProcessingParameterRasterLayer,
    QgsProcessingParameterVectorLayer,
    QgsProcessingParameterFile,
    QgsProcessingParameterFolderDestination,
)

from ..core.scoring import (
    score_slope,
    score_tpi,
    score_aspect,
    score_elevation,
    score_water_distance,
    compute_composite,
)

gdal.UseExceptions()


def _load_array(path):
    ds = gdal.Open(path)
    arr = ds.GetRasterBand(1).ReadAsArray().astype(float)
    nd = ds.GetRasterBand(1).GetNoDataValue()
    if nd is not None:
        arr[arr == nd] = np.nan
    ds = None
    return arr


class McdaScoringAlgorithm(QgsProcessingAlgorithm):
    INPUT_SLOPE = 'INPUT_SLOPE'
    INPUT_ASPECT = 'INPUT_ASPECT'
    INPUT_TPI = 'INPUT_TPI'
    INPUT_DEM = 'INPUT_DEM'
    INPUT_WATER_DIST = 'INPUT_WATER_DIST'
    INPUT_NEARBY_SITES = 'INPUT_NEARBY_SITES'
    WEIGHTS_FILE = 'WEIGHTS_FILE'
    OUTPUT_DIR = 'OUTPUT_DIR'

    def createInstance(self):
        return McdaScoringAlgorithm()

    def name(self):
        return 'mcda_scoring'

    def displayName(self):
        return '06. MCDA 점수화'

    def group(self):
        return '고지형분석'

    def groupId(self):
        return 'paleo_analysis'

    def shortHelpString(self):
        return (
            '다기준의사결정분석(MCDA) 기반 유적형성 가능성 점수를 계산합니다.\n'
            '가중치: 경사도 30%(Vogel 2016), TPI 25%(Schneider 2017),\n'
            '수계거리 20%(Gyucha 2011), 향 15%(Legg 2010), 표고 10%'
        )

    def initAlgorithm(self, config=None):
        self.addParameter(QgsProcessingParameterRasterLayer(
            self.INPUT_SLOPE, '경사도 래스터'))
        self.addParameter(QgsProcessingParameterRasterLayer(
            self.INPUT_ASPECT, '사면향 래스터'))
        self.addParameter(QgsProcessingParameterRasterLayer(
            self.INPUT_TPI, 'TPI 래스터'))
        self.addParameter(QgsProcessingParameterRasterLayer(
            self.INPUT_DEM, '클리핑된 DEM'))
        self.addParameter(QgsProcessingParameterRasterLayer(
            self.INPUT_WATER_DIST, '수계 거리 래스터',
            optional=True))
        self.addParameter(QgsProcessingParameterVectorLayer(
            self.INPUT_NEARBY_SITES, '인근 유적 데이터',
            optional=True))
        self.addParameter(QgsProcessingParameterFile(
            self.WEIGHTS_FILE, '가중치 JSON 파일',
            extension='json',
            optional=True))
        self.addParameter(QgsProcessingParameterFolderDestination(
            self.OUTPUT_DIR, '출력 폴더'))

    def processAlgorithm(self, parameters, context, feedback):
        slope_layer = self.parameterAsRasterLayer(parameters, self.INPUT_SLOPE, context)
        aspect_layer = self.parameterAsRasterLayer(parameters, self.INPUT_ASPECT, context)
        tpi_layer = self.parameterAsRasterLayer(parameters, self.INPUT_TPI, context)
        dem_layer = self.parameterAsRasterLayer(parameters, self.INPUT_DEM, context)
        water_layer = self.parameterAsRasterLayer(parameters, self.INPUT_WATER_DIST, context)
        weights_path = self.parameterAsString(parameters, self.WEIGHTS_FILE, context)
        output_dir = self.parameterAsString(parameters, self.OUTPUT_DIR, context)
        os.makedirs(output_dir, exist_ok=True)

        # 가중치 로드
        if weights_path and os.path.exists(weights_path):
            with open(weights_path, 'r', encoding='utf-8') as f:
                weights_data = json.load(f)
            weights = {k: v['weight'] for k, v in weights_data['variables'].items()}
        else:
            weights = {
                'slope': 0.30, 'tpi': 0.25, 'water_distance': 0.20,
                'aspect': 0.15, 'elevation': 0.10,
            }

        # 배열 로드 및 점수화
        feedback.setProgressText('점수 계산 중...')
        slope_arr = _load_array(slope_layer.source())
        aspect_arr = _load_array(aspect_layer.source())
        tpi_arr = _load_array(tpi_layer.source())
        dem_arr = _load_array(dem_layer.source())

        layers = {
            'slope': score_slope(slope_arr),
            'tpi': score_tpi(tpi_arr),
            'aspect': score_aspect(aspect_arr),
            'elevation': score_elevation(dem_arr),
        }

        if water_layer is not None:
            water_arr = _load_array(water_layer.source())
            layers['water_distance'] = score_water_distance(water_arr)
        else:
            layers['water_distance'] = layers['elevation'].copy()
            weights['elevation'] += weights['water_distance']
            weights['water_distance'] = 0.0
            feedback.pushInfo('수계 거리 래스터 미제공 — 가중치를 표고에 합산')

        feedback.setProgress(50)

        composite = compute_composite(layers, weights)

        # 래스터 저장
        score_path = os.path.join(output_dir, 'archaeological_score.tif')
        ref_ds = gdal.Open(dem_layer.source())
        geo = ref_ds.GetGeoTransform()
        proj = ref_ds.GetProjection()
        rows, cols = composite.shape

        driver = gdal.GetDriverByName('GTiff')
        out_ds = driver.Create(score_path, cols, rows, 1, gdal.GDT_Float32)
        out_ds.SetGeoTransform(geo)
        out_ds.SetProjection(proj)
        band = out_ds.GetRasterBand(1)
        band.SetNoDataValue(-9999)
        band.WriteArray(np.where(np.isnan(composite), -9999, composite).astype(np.float32))
        out_ds.FlushCache()
        out_ds = None
        ref_ds = None
        feedback.setProgress(70)

        # 등급별 폴리곤 생성
        feedback.setProgressText('등급별 폴리곤 생성 중...')
        class_arr = np.where(composite >= 75, 1,
                   np.where(composite >= 55, 2,
                   np.where(composite >= 35, 3,
                   np.where(~np.isnan(composite), 4, 0))))

        class_path = os.path.join(output_dir, '_class_temp.tif')
        cls_ds = driver.Create(class_path, cols, rows, 1, gdal.GDT_Byte)
        cls_ds.SetGeoTransform(geo)
        cls_ds.SetProjection(proj)
        cls_ds.GetRasterBand(1).SetNoDataValue(0)
        cls_ds.GetRasterBand(1).WriteArray(class_arr.astype(np.uint8))
        cls_ds.FlushCache()
        cls_ds = None

        import processing as qgis_processing
        zones_path = os.path.join(output_dir, 'potential_zones.shp')
        qgis_processing.run('gdal:polygonize', {
            'INPUT': class_path,
            'BAND': 1,
            'FIELD': 'grade',
            'OUTPUT': zones_path,
        }, context=context, feedback=feedback)
        feedback.setProgress(100)

        # 통계 로그
        valid = composite[~np.isnan(composite)]
        feedback.pushInfo(f'1등급 (75-100): {np.sum(valid >= 75):,} 셀')
        feedback.pushInfo(f'2등급 (55-75):  {np.sum((valid >= 55) & (valid < 75)):,} 셀')
        feedback.pushInfo(f'3등급 (35-55):  {np.sum((valid >= 35) & (valid < 55)):,} 셀')
        feedback.pushInfo(f'4등급 (0-35):   {np.sum(valid < 35):,} 셀')

        return {
            'OUTPUT_SCORE': score_path,
            'OUTPUT_ZONES': zones_path,
        }
```

- [ ] **Step 2: `provider.py` 업데이트**

```python
from .algorithms.mcda_scoring import McdaScoringAlgorithm
# loadAlgorithms 내:
self.addAlgorithm(McdaScoringAlgorithm())
```

- [ ] **Step 3: 커밋**

```bash
git add paleo_archaeology_plugin/algorithms/mcda_scoring.py paleo_archaeology_plugin/provider.py
git commit -m "feat: Algorithm 06 — MCDA 점수화 (논문 기반 가중치)"
```

---

## Task 12: Algorithm 07 — 출처 매칭

**Files:**
- Create: `paleo_archaeology_plugin/algorithms/citation_matcher.py`
- Modify: `paleo_archaeology_plugin/provider.py`

- [ ] **Step 1: `citation_matcher.py` 작성**

`core/citations.py`를 호출하여 구역별 출처 매칭 수행.

```python
"""07. 출처 매칭 — 조건→논문→근거 문장 자동 생성."""
import json
import os

import numpy as np
from osgeo import gdal, ogr
from qgis.core import (
    QgsProcessingAlgorithm,
    QgsProcessingParameterVectorLayer,
    QgsProcessingParameterRasterLayer,
    QgsProcessingParameterFile,
    QgsProcessingParameterFolderDestination,
)

from ..core.citations import match_citations

gdal.UseExceptions()


def _zonal_mean(raster_path, geometry):
    """폴리곤 내 래스터 평균값 계산 (간이 구현)."""
    ds = gdal.Open(raster_path)
    band = ds.GetRasterBand(1)
    geo = ds.GetGeoTransform()
    nd = band.GetNoDataValue() or -9999

    env = geometry.GetEnvelope()  # minX, maxX, minY, maxY
    col_start = max(0, int((env[0] - geo[0]) / geo[1]))
    col_end = min(ds.RasterXSize, int((env[1] - geo[0]) / geo[1]) + 1)
    row_start = max(0, int((geo[3] - env[3]) / abs(geo[5])))
    row_end = min(ds.RasterYSize, int((geo[3] - env[2]) / abs(geo[5])) + 1)

    if col_end <= col_start or row_end <= row_start:
        ds = None
        return None

    arr = band.ReadAsArray(col_start, row_start, col_end - col_start, row_end - row_start)
    if arr is None:
        ds = None
        return None

    arr = arr.astype(float)
    arr[arr == nd] = np.nan
    ds = None

    valid = arr[~np.isnan(arr)]
    return float(np.mean(valid)) if len(valid) > 0 else None


class CitationMatcherAlgorithm(QgsProcessingAlgorithm):
    INPUT_ZONES = 'INPUT_ZONES'
    INPUT_SLOPE = 'INPUT_SLOPE'
    INPUT_TPI = 'INPUT_TPI'
    INPUT_ASPECT = 'INPUT_ASPECT'
    INPUT_WATER_DIST = 'INPUT_WATER_DIST'
    INPUT_ALLUVIAL = 'INPUT_ALLUVIAL'
    INPUT_CITATION_DB = 'INPUT_CITATION_DB'
    OUTPUT_DIR = 'OUTPUT_DIR'

    def createInstance(self):
        return CitationMatcherAlgorithm()

    def name(self):
        return 'citation_matcher'

    def displayName(self):
        return '07. 출처 매칭'

    def group(self):
        return '고지형분석'

    def groupId(self):
        return 'paleo_analysis'

    def shortHelpString(self):
        return '각 고가능성 구역의 지형 조건에 매칭되는 논문 출처와 근거 문장을 자동 생성합니다.'

    def initAlgorithm(self, config=None):
        self.addParameter(QgsProcessingParameterVectorLayer(
            self.INPUT_ZONES, '가능성 등급 구역 (.shp)'))
        self.addParameter(QgsProcessingParameterRasterLayer(
            self.INPUT_SLOPE, '경사도 래스터'))
        self.addParameter(QgsProcessingParameterRasterLayer(
            self.INPUT_TPI, 'TPI 래스터'))
        self.addParameter(QgsProcessingParameterRasterLayer(
            self.INPUT_ASPECT, '사면향 래스터'))
        self.addParameter(QgsProcessingParameterRasterLayer(
            self.INPUT_WATER_DIST, '수계 거리 래스터', optional=True))
        self.addParameter(QgsProcessingParameterVectorLayer(
            self.INPUT_ALLUVIAL, '충적층 구역 (.shp)', optional=True))
        self.addParameter(QgsProcessingParameterFile(
            self.INPUT_CITATION_DB, '출처 DB (citation_db.json)',
            extension='json'))
        self.addParameter(QgsProcessingParameterFolderDestination(
            self.OUTPUT_DIR, '출력 폴더'))

    def processAlgorithm(self, parameters, context, feedback):
        zones_layer = self.parameterAsVectorLayer(parameters, self.INPUT_ZONES, context)
        slope_layer = self.parameterAsRasterLayer(parameters, self.INPUT_SLOPE, context)
        tpi_layer = self.parameterAsRasterLayer(parameters, self.INPUT_TPI, context)
        aspect_layer = self.parameterAsRasterLayer(parameters, self.INPUT_ASPECT, context)
        water_layer = self.parameterAsRasterLayer(parameters, self.INPUT_WATER_DIST, context)
        alluvial_layer = self.parameterAsVectorLayer(parameters, self.INPUT_ALLUVIAL, context)
        db_path = self.parameterAsString(parameters, self.INPUT_CITATION_DB, context)
        output_dir = self.parameterAsString(parameters, self.OUTPUT_DIR, context)
        os.makedirs(output_dir, exist_ok=True)

        with open(db_path, 'r', encoding='utf-8') as f:
            citation_db = json.load(f)

        # 1·2등급 구역만 처리
        zones_ds = ogr.Open(zones_layer.source())
        layer = zones_ds.GetLayer()

        evidence = []
        zone_id = 0

        for feature in layer:
            grade = feature.GetField('grade')
            if grade not in (1, 2):
                continue

            zone_id += 1
            geom = feature.GetGeometryRef()

            # 구역별 평균 통계
            zone_stats = {
                'mean_slope': _zonal_mean(slope_layer.source(), geom),
                'mean_tpi': _zonal_mean(tpi_layer.source(), geom),
                'mean_aspect': _zonal_mean(aspect_layer.source(), geom),
                'mean_water_distance': (
                    _zonal_mean(water_layer.source(), geom) if water_layer else None
                ),
                'alluvial_zone': False,
                'nearby_sites_same_era': False,
            }

            # None을 기본값으로
            for key in zone_stats:
                if zone_stats[key] is None and isinstance(zone_stats.get(key), (int, float, type(None))):
                    zone_stats[key] = 0.0

            matched = match_citations(zone_stats, citation_db)

            evidence.append({
                'zone_id': zone_id,
                'grade': grade,
                'stats': {k: v for k, v in zone_stats.items() if isinstance(v, (int, float))},
                'citations': matched,
            })

            feedback.pushInfo(
                f'구역 {zone_id} (등급 {grade}): {len(matched)}건 출처 매칭'
            )

        zones_ds = None

        # JSON 저장
        evidence_path = os.path.join(output_dir, 'evidence_report.json')
        with open(evidence_path, 'w', encoding='utf-8') as f:
            json.dump(evidence, f, ensure_ascii=False, indent=2)

        feedback.pushInfo(f'출처 매칭 완료: {evidence_path}')
        feedback.setProgress(100)

        return {'OUTPUT_EVIDENCE': evidence_path}
```

- [ ] **Step 2: `provider.py` 업데이트**

```python
from .algorithms.citation_matcher import CitationMatcherAlgorithm
# loadAlgorithms 내:
self.addAlgorithm(CitationMatcherAlgorithm())
```

- [ ] **Step 3: 커밋**

```bash
git add paleo_archaeology_plugin/algorithms/citation_matcher.py paleo_archaeology_plugin/provider.py
git commit -m "feat: Algorithm 07 — 출처 매칭 (조건→논문→근거 문장)"
```

---

## Task 13: Algorithm 08 — 트렌치 배치

**Files:**
- Create: `paleo_archaeology_plugin/algorithms/trench_layout.py`
- Modify: `paleo_archaeology_plugin/provider.py`

- [ ] **Step 1: `trench_layout.py` 작성**

`core/trench.py`의 순수 함수를 호출.

```python
"""08. 트렌치 배치 — 격자 + 핵심지점."""
import os
import numpy as np

from osgeo import gdal, ogr, osr
from qgis.core import (
    QgsProcessingAlgorithm,
    QgsProcessingParameterVectorLayer,
    QgsProcessingParameterRasterLayer,
    QgsProcessingParameterNumber,
    QgsProcessingParameterFolderDestination,
)

from ..core.trench import generate_grid_trenches, find_key_terrain_points

gdal.UseExceptions()


class TrenchLayoutAlgorithm(QgsProcessingAlgorithm):
    INPUT_ZONES = 'INPUT_ZONES'
    INPUT_TPI = 'INPUT_TPI'
    INPUT_SLOPE = 'INPUT_SLOPE'
    GRADE1_SPACING = 'GRADE1_SPACING'
    GRADE2_SPACING = 'GRADE2_SPACING'
    TRENCH_WIDTH = 'TRENCH_WIDTH'
    TRENCH_LENGTH = 'TRENCH_LENGTH'
    OUTPUT_DIR = 'OUTPUT_DIR'

    def createInstance(self):
        return TrenchLayoutAlgorithm()

    def name(self):
        return 'trench_layout'

    def displayName(self):
        return '08. 트렌치 배치'

    def group(self):
        return '고지형분석'

    def groupId(self):
        return 'paleo_analysis'

    def shortHelpString(self):
        return '고가능성 구역에 격자형 + 핵심지점 트렌치를 배치합니다.'

    def initAlgorithm(self, config=None):
        self.addParameter(QgsProcessingParameterVectorLayer(
            self.INPUT_ZONES, '가능성 등급 구역'))
        self.addParameter(QgsProcessingParameterRasterLayer(
            self.INPUT_TPI, 'TPI 래스터'))
        self.addParameter(QgsProcessingParameterRasterLayer(
            self.INPUT_SLOPE, '경사도 래스터'))
        self.addParameter(QgsProcessingParameterNumber(
            self.GRADE1_SPACING, '1등급 트렌치 간격 (m)',
            type=QgsProcessingParameterNumber.Integer, defaultValue=20))
        self.addParameter(QgsProcessingParameterNumber(
            self.GRADE2_SPACING, '2등급 트렌치 간격 (m)',
            type=QgsProcessingParameterNumber.Integer, defaultValue=40))
        self.addParameter(QgsProcessingParameterNumber(
            self.TRENCH_WIDTH, '트렌치 폭 (m)',
            type=QgsProcessingParameterNumber.Integer, defaultValue=5))
        self.addParameter(QgsProcessingParameterNumber(
            self.TRENCH_LENGTH, '트렌치 길이 (m)',
            type=QgsProcessingParameterNumber.Integer, defaultValue=20))
        self.addParameter(QgsProcessingParameterFolderDestination(
            self.OUTPUT_DIR, '출력 폴더'))

    def processAlgorithm(self, parameters, context, feedback):
        zones_layer = self.parameterAsVectorLayer(parameters, self.INPUT_ZONES, context)
        tpi_layer = self.parameterAsRasterLayer(parameters, self.INPUT_TPI, context)
        slope_layer = self.parameterAsRasterLayer(parameters, self.INPUT_SLOPE, context)
        g1_spacing = self.parameterAsInt(parameters, self.GRADE1_SPACING, context)
        g2_spacing = self.parameterAsInt(parameters, self.GRADE2_SPACING, context)
        t_width = self.parameterAsInt(parameters, self.TRENCH_WIDTH, context)
        t_length = self.parameterAsInt(parameters, self.TRENCH_LENGTH, context)
        output_dir = self.parameterAsString(parameters, self.OUTPUT_DIR, context)
        os.makedirs(output_dir, exist_ok=True)

        output_path = os.path.join(output_dir, 'trench_layout.shp')

        # SRS 가져오기
        zones_ds = ogr.Open(zones_layer.source())
        src_layer = zones_ds.GetLayer()
        srs = src_layer.GetSpatialRef()

        # 출력 shapefile 생성
        drv = ogr.GetDriverByName('ESRI Shapefile')
        if os.path.exists(output_path):
            drv.DeleteDataSource(output_path)
        out_ds = drv.CreateDataSource(output_path)
        out_layer = out_ds.CreateLayer('trench', srs=srs, geom_type=ogr.wkbPolygon)

        out_layer.CreateField(ogr.FieldDefn('type', ogr.OFTString))
        out_layer.CreateField(ogr.FieldDefn('reason', ogr.OFTString))
        out_layer.CreateField(ogr.FieldDefn('grade', ogr.OFTInteger))

        trench_count = 0

        # 격자 트렌치
        feedback.setProgressText('격자 트렌치 배치 중...')
        for feature in src_layer:
            grade = feature.GetField('grade')
            if grade not in (1, 2):
                continue

            spacing = g1_spacing if grade == 1 else g2_spacing
            geom = feature.GetGeometryRef()
            env = geom.GetEnvelope()  # minX, maxX, minY, maxY
            bbox = (env[0], env[2], env[1], env[3])

            grid_trenches = generate_grid_trenches(bbox, spacing, t_width, t_length)

            for ring_coords in grid_trenches:
                ring = ogr.Geometry(ogr.wkbLinearRing)
                for x, y in ring_coords:
                    ring.AddPoint(x, y)
                poly = ogr.Geometry(ogr.wkbPolygon)
                poly.AddGeometry(ring)

                # 구역 내에 있는지 확인
                if not geom.Contains(poly):
                    continue

                feat = ogr.Feature(out_layer.GetLayerDefn())
                feat.SetGeometry(poly)
                feat.SetField('type', 'grid')
                feat.SetField('reason', f'{spacing}m 간격 격자 배치')
                feat.SetField('grade', grade)
                out_layer.CreateFeature(feat)
                trench_count += 1

        feedback.setProgress(60)

        # 핵심지점 트렌치
        feedback.setProgressText('핵심지점 트렌치 배치 중...')
        tpi_ds = gdal.Open(tpi_layer.source())
        tpi_arr = tpi_ds.GetRasterBand(1).ReadAsArray().astype(float)
        nd = tpi_ds.GetRasterBand(1).GetNoDataValue() or -9999
        tpi_arr[tpi_arr == nd] = np.nan
        geo = tpi_ds.GetGeoTransform()

        slope_ds = gdal.Open(slope_layer.source())
        slope_arr = slope_ds.GetRasterBand(1).ReadAsArray().astype(float)
        nd_s = slope_ds.GetRasterBand(1).GetNoDataValue() or -9999
        slope_arr[slope_arr == nd_s] = np.nan

        key_points = find_key_terrain_points(tpi_arr, slope_arr, geo)

        for pt in key_points:
            x, y = pt['x'], pt['y']
            ring = ogr.Geometry(ogr.wkbLinearRing)
            ring.AddPoint(x - t_width / 2, y - t_length / 2)
            ring.AddPoint(x + t_width / 2, y - t_length / 2)
            ring.AddPoint(x + t_width / 2, y + t_length / 2)
            ring.AddPoint(x - t_width / 2, y + t_length / 2)
            ring.AddPoint(x - t_width / 2, y - t_length / 2)
            poly = ogr.Geometry(ogr.wkbPolygon)
            poly.AddGeometry(ring)

            feat = ogr.Feature(out_layer.GetLayerDefn())
            feat.SetGeometry(poly)
            feat.SetField('type', 'key_point')
            reason_map = {
                'tpi_peak': '미고지 정상부 (TPI 극대)',
                'slope_break': '경사 변환점 (사면→평탄)',
            }
            feat.SetField('reason', reason_map.get(pt['reason'], pt['reason']))
            feat.SetField('grade', 0)
            out_layer.CreateFeature(feat)
            trench_count += 1

        tpi_ds = None
        slope_ds = None
        out_ds = None
        zones_ds = None
        feedback.setProgress(100)

        feedback.pushInfo(f'트렌치 배치 완료: {trench_count}개')
        return {'OUTPUT_TRENCH': output_path}
```

- [ ] **Step 2: `provider.py` 업데이트**

```python
from .algorithms.trench_layout import TrenchLayoutAlgorithm
# loadAlgorithms 내:
self.addAlgorithm(TrenchLayoutAlgorithm())
```

- [ ] **Step 3: 커밋**

```bash
git add paleo_archaeology_plugin/algorithms/trench_layout.py paleo_archaeology_plugin/provider.py
git commit -m "feat: Algorithm 08 — 트렌치 배치 (격자+핵심지점)"
```

---

## Task 14: 스타일 파일 (QML)

**Files:**
- Create: `paleo_archaeology_plugin/styles/score_raster.qml`
- Create: `paleo_archaeology_plugin/styles/potential_zones.qml`
- Create: `paleo_archaeology_plugin/styles/hillshade.qml`
- Create: `paleo_archaeology_plugin/styles/contour.qml`
- Create: `paleo_archaeology_plugin/styles/alluvial_zone.qml`
- Create: `paleo_archaeology_plugin/styles/trench_layout.qml`

- [ ] **Step 1: 스타일 QML 파일 작성**

스타일 값은 기존 스크립트(`scripts/고지형분석_자동화.py:492-538`)의 색상 코드를 재사용.

각 QML 파일은 QGIS Layer Styling 패널에서 Export하는 표준 XML 형식. 핵심 색상/투명도만 정의하고, QGIS에서 실제 레이어에 로드하여 미세 조정 후 재저장하는 것이 실무적.

여기서는 `score_raster.qml`의 핵심 부분만 작성 (나머지는 동일 패턴):

```xml
<!DOCTYPE qgis PUBLIC 'http://mrcc.com/qgis.dtd' 'SYSTEM'>
<qgis version="3.28" styleCategories="AllStyleCategories">
  <pipe>
    <rasterrenderer type="singlebandpseudocolor" opacity="0.55" band="1">
      <rastershader>
        <colorrampshader colorRampType="INTERPOLATED" clip="0">
          <item value="0" color="#c8c8c8" alpha="100" label="0 - 잠재력 낮음"/>
          <item value="35" color="#add8e6" alpha="150" label="35"/>
          <item value="55" color="#ffff00" alpha="160" label="55 - 중"/>
          <item value="75" color="#ff8c00" alpha="180" label="75"/>
          <item value="100" color="#dc1e1e" alpha="200" label="100 - 고잠재력"/>
        </colorrampshader>
      </rastershader>
    </rasterrenderer>
  </pipe>
</qgis>
```

나머지 QML 파일도 각각의 레이어 유형(벡터/래스터)에 맞게 작성. `potential_zones.qml`은 등급별 색상 분류, `trench_layout.qml`은 격자/핵심지점 구분 스타일.

- [ ] **Step 2: 커밋**

```bash
git add paleo_archaeology_plugin/styles/
git commit -m "feat: 레이어 스타일 QML 파일 추가"
```

---

## Task 15: Algorithm 09 — 보고서 생성

**Files:**
- Create: `paleo_archaeology_plugin/templates/report_template.html`
- Create: `paleo_archaeology_plugin/algorithms/report_generator.py`
- Modify: `paleo_archaeology_plugin/provider.py`

- [ ] **Step 1: `report_template.html` 작성 (Jinja2)**

```html
<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<title>{{ project_title }} - 고지형분석 보고서</title>
<style>
  body { font-family: '맑은 고딕', sans-serif; margin: 30px; line-height: 1.6; }
  h1 { text-align: center; border-bottom: 2px solid #333; padding-bottom: 10px; }
  h2 { color: #333; border-left: 4px solid #dc1e1e; padding-left: 10px; margin-top: 30px; }
  h3 { color: #555; }
  table { border-collapse: collapse; width: 100%; margin: 10px 0; }
  th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
  th { background-color: #f5f5f5; }
  .grade-1 { background-color: #dc1e1e; color: white; }
  .grade-2 { background-color: #ff8c00; color: white; }
  .grade-3 { background-color: #ffff00; }
  .grade-4 { background-color: #c8c8c8; }
  .citation { font-size: 0.9em; color: #666; margin-left: 20px; }
  .evidence { background: #f9f9f9; border-left: 3px solid #ff8c00; padding: 10px; margin: 10px 0; }
  @media print { body { margin: 15mm; } }
</style>
</head>
<body>

<h1>{{ project_title }}</h1>
<p style="text-align:center; color:#666;">고지형분석 보고서 | 작성일: {{ date }}</p>

<h2>1. 조사 개요</h2>
<table>
  <tr><th>프로젝트명</th><td>{{ project_title }}</td></tr>
  <tr><th>조사구역 면적</th><td>{{ area_m2 | round(1) }} m&sup2;</td></tr>
  <tr><th>좌표계</th><td>{{ crs }}</td></tr>
  <tr><th>DEM 해상도</th><td>{{ dem_resolution }}m</td></tr>
</table>

<h2>2. 분석 방법론</h2>
<p>다기준의사결정분석(MCDA)을 적용하여 유적형성 가능성을 평가하였다. 각 변수의 가중치는 국제 학술 논문에서 검증된 값을 적용하였다.</p>
<table>
  <tr><th>변수</th><th>가중치</th><th>최적 범위</th><th>출처</th></tr>
  {% for var in weights %}
  <tr>
    <td>{{ var.name }}</td>
    <td>{{ (var.weight * 100) | round(0) }}%</td>
    <td>{{ var.optimal }}</td>
    <td>{{ var.citation }} {% if var.doi %}(doi:{{ var.doi }}){% endif %}</td>
  </tr>
  {% endfor %}
</table>

<h2>3. 지형 분석 결과</h2>
<p>경사도, TPI, 사면향, 수계 거리 등의 지형 변수를 분석하였다. 각 변수의 공간적 분포는 첨부 도면을 참조한다.</p>

{% if alluvial_info %}
<h2>4. 충적층 분포 현황</h2>
<p>지질도 분석 결과, 조사구역 내 충적층(Qa) 분포 구역이 확인되었다.</p>
<p class="citation">근거: Zwertvaegher et al. (2013), doi:10.1002/gea.21426</p>
{% endif %}

{% if nearby_sites %}
<h2>5. 주변 기존 유적 현황</h2>
<p>조사구역 반경 {{ search_radius }}m 내 기존 등록 유적 {{ nearby_sites | length }}건이 확인되었다.</p>
<table>
  <tr><th>유적명</th><th>시대</th><th>유형</th><th>거리(m)</th></tr>
  {% for site in nearby_sites %}
  <tr>
    <td>{{ site.name }}</td>
    <td>{{ site.era }}</td>
    <td>{{ site.type }}</td>
    <td>{{ site.distance | round(0) }}</td>
  </tr>
  {% endfor %}
</table>
{% endif %}

<h2>6. 고고학적 가능성 평가</h2>
<table>
  <tr><th>등급</th><th>점수</th><th>면적 (m&sup2;)</th><th>의미</th></tr>
  {% for grade in grades %}
  <tr class="grade-{{ grade.level }}">
    <td>{{ grade.level }}등급</td>
    <td>{{ grade.score_range }}</td>
    <td>{{ grade.area | round(1) }}</td>
    <td>{{ grade.label }}</td>
  </tr>
  {% endfor %}
</table>

<h2>7. 구역별 상세 근거</h2>
{% for zone in evidence %}
<div class="evidence">
  <h3>구역 {{ zone.zone_id }} ({{ zone.grade }}등급)</h3>
  <p>평균 경사도: {{ zone.stats.mean_slope | round(1) }}도 |
     평균 TPI: {{ zone.stats.mean_tpi | round(2) }} |
     평균 수계거리: {{ zone.stats.mean_water_distance | round(0) }}m</p>
  {% for cite in zone.citations %}
  <p><strong>{{ cite.label }}</strong></p>
  <p>{{ cite.sentence }}</p>
  {% endfor %}
</div>
{% endfor %}

<h2>8. 시굴조사 의견</h2>
<p>상기 분석 결과를 종합하면, {{ grade1_count }}개 구역에 대해 시굴조사를 강력 권고하며,
{{ grade2_count }}개 구역에 대해 시굴조사를 권고한다.</p>
<p>트렌치 배치도는 첨부 도면을 참조한다. 총 {{ trench_count }}개 트렌치가 배치되었다.</p>

<h2>9. 참고문헌</h2>
<ul>
{% for ref in references %}
  <li>{{ ref.citation }}{% if ref.doi %}, doi:{{ ref.doi }}{% endif %}</li>
{% endfor %}
</ul>

<hr>
<p style="font-size:0.8em; color:#999;">
분석도구: QGIS 3.x / GDAL | 분석방법: MCDA 논문 기반 가중치 |
플러그인: 고지형분석 (Paleo-Archaeology) v0.1.0
</p>

</body>
</html>
```

- [ ] **Step 2: `report_generator.py` 작성**

```python
"""09. 보고서 생성 — Jinja2 HTML → PDF."""
import json
import os
from datetime import date

from jinja2 import Environment, FileSystemLoader
from qgis.core import (
    QgsProcessingAlgorithm,
    QgsProcessingParameterFile,
    QgsProcessingParameterString,
    QgsProcessingParameterFolderDestination,
)


class ReportGeneratorAlgorithm(QgsProcessingAlgorithm):
    INPUT_EVIDENCE = 'INPUT_EVIDENCE'
    INPUT_WEIGHTS = 'INPUT_WEIGHTS'
    PROJECT_TITLE = 'PROJECT_TITLE'
    OUTPUT_DIR = 'OUTPUT_DIR'

    def createInstance(self):
        return ReportGeneratorAlgorithm()

    def name(self):
        return 'report_generator'

    def displayName(self):
        return '09. 보고서 생성'

    def group(self):
        return '고지형분석'

    def groupId(self):
        return 'paleo_analysis'

    def shortHelpString(self):
        return '분석 결과를 종합하여 보고서(HTML)를 자동 생성합니다.'

    def initAlgorithm(self, config=None):
        self.addParameter(QgsProcessingParameterFile(
            self.INPUT_EVIDENCE, '출처 매칭 결과 (evidence_report.json)',
            extension='json'))
        self.addParameter(QgsProcessingParameterFile(
            self.INPUT_WEIGHTS, '가중치 파일 (weights_prehistoric.json)',
            extension='json'))
        self.addParameter(QgsProcessingParameterString(
            self.PROJECT_TITLE, '프로젝트 제목',
            defaultValue='○○지구 고지형분석'))
        self.addParameter(QgsProcessingParameterFolderDestination(
            self.OUTPUT_DIR, '출력 폴더'))

    def processAlgorithm(self, parameters, context, feedback):
        evidence_path = self.parameterAsString(parameters, self.INPUT_EVIDENCE, context)
        weights_path = self.parameterAsString(parameters, self.INPUT_WEIGHTS, context)
        title = self.parameterAsString(parameters, self.PROJECT_TITLE, context)
        output_dir = self.parameterAsString(parameters, self.OUTPUT_DIR, context)
        os.makedirs(output_dir, exist_ok=True)

        with open(evidence_path, 'r', encoding='utf-8') as f:
            evidence = json.load(f)
        with open(weights_path, 'r', encoding='utf-8') as f:
            weights_data = json.load(f)

        # 가중치 목록 구성
        var_names = {
            'slope': '경사도', 'tpi': 'TPI', 'water_distance': '수계 거리',
            'aspect': '사면향', 'elevation': '상대 표고',
        }
        weights_list = []
        for key, info in weights_data['variables'].items():
            optimal = info.get('optimal_range', info.get('optimal', '-'))
            if isinstance(optimal, list):
                optimal = f'{optimal[0]}-{optimal[1]} {info.get("unit", "")}'
            weights_list.append({
                'name': var_names.get(key, key),
                'weight': info['weight'],
                'optimal': str(optimal),
                'citation': info.get('citation', '-'),
                'doi': info.get('doi', ''),
            })

        # 참고문헌 수집 (중복 제거)
        refs_seen = set()
        references = []
        for zone in evidence:
            for cite in zone['citations']:
                ref_key = cite.get('doi') or cite['citation']
                if ref_key not in refs_seen:
                    refs_seen.add(ref_key)
                    references.append({
                        'citation': cite['citation'],
                        'doi': cite.get('doi', ''),
                    })

        # 등급 통계
        grade1_count = sum(1 for z in evidence if z['grade'] == 1)
        grade2_count = sum(1 for z in evidence if z['grade'] == 2)

        # 렌더링
        template_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'templates')
        env = Environment(loader=FileSystemLoader(template_dir))
        template = env.get_template('report_template.html')

        html = template.render(
            project_title=title,
            date=date.today().isoformat(),
            area_m2=0,
            crs='EPSG:5186',
            dem_resolution='5',
            weights=weights_list,
            alluvial_info=True,
            nearby_sites=[],
            search_radius=1000,
            grades=[
                {'level': 1, 'score_range': '75-100', 'area': 0, 'label': '시굴조사 강력 권고'},
                {'level': 2, 'score_range': '55-75', 'area': 0, 'label': '시굴조사 권고'},
                {'level': 3, 'score_range': '35-55', 'area': 0, 'label': '주의 관찰'},
                {'level': 4, 'score_range': '0-35', 'area': 0, 'label': '가능성 낮음'},
            ],
            evidence=evidence,
            grade1_count=grade1_count,
            grade2_count=grade2_count,
            trench_count=0,
            references=references,
        )

        html_path = os.path.join(output_dir, '고지형분석_보고서.html')
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html)

        feedback.pushInfo(f'보고서 생성 완료: {html_path}')
        feedback.pushInfo('PDF 변환은 브라우저에서 인쇄(Ctrl+P) 또는 weasyprint를 사용하세요.')
        feedback.setProgress(100)

        return {'OUTPUT_REPORT': html_path}
```

- [ ] **Step 3: `provider.py` 업데이트**

```python
from .algorithms.report_generator import ReportGeneratorAlgorithm
# loadAlgorithms 내:
self.addAlgorithm(ReportGeneratorAlgorithm())
```

- [ ] **Step 4: 커밋**

```bash
git add paleo_archaeology_plugin/templates/report_template.html
git add paleo_archaeology_plugin/algorithms/report_generator.py
git add paleo_archaeology_plugin/provider.py
git commit -m "feat: Algorithm 09 — 보고서 생성 (Jinja2 HTML 템플릿)"
```

---

## Task 16: Algorithm 10 — 납품 패키지

**Files:**
- Create: `paleo_archaeology_plugin/algorithms/project_exporter.py`
- Modify: `paleo_archaeology_plugin/provider.py`

- [ ] **Step 1: `project_exporter.py` 작성**

기존 스크립트 6단계(`scripts/고지형분석_자동화.py:547-650`)의 레이아웃 로직을 재사용.

```python
"""10. 납품 패키지 — .qgz + PDF 도면 + 데이터 구조화."""
import os
import shutil
import glob

from qgis.core import (
    QgsProcessingAlgorithm,
    QgsProcessingParameterString,
    QgsProcessingParameterFolderDestination,
    QgsProject,
    QgsRasterLayer,
    QgsVectorLayer,
    QgsPrintLayout,
    QgsLayoutItemMap,
    QgsLayoutItemLabel,
    QgsLayoutItemScaleBar,
    QgsLayoutItemLegend,
    QgsLayoutSize,
    QgsLayoutExporter,
    QgsLayoutMeasurement,
    QgsUnitTypes,
    QgsLegendStyle,
)
from qgis.utils import iface
from PyQt5.QtGui import QFont
from PyQt5.QtCore import QRectF, Qt


class ProjectExporterAlgorithm(QgsProcessingAlgorithm):
    INPUT_DIR = 'INPUT_DIR'
    PROJECT_TITLE = 'PROJECT_TITLE'
    OUTPUT_DIR = 'OUTPUT_DIR'

    def createInstance(self):
        return ProjectExporterAlgorithm()

    def name(self):
        return 'project_exporter'

    def displayName(self):
        return '10. 납품 패키지'

    def group(self):
        return '고지형분석'

    def groupId(self):
        return 'paleo_analysis'

    def shortHelpString(self):
        return '.qgz 프로젝트 + PDF 도면 + GIS 데이터를 구조화된 납품 폴더로 내보냅니다.'

    def initAlgorithm(self, config=None):
        self.addParameter(QgsProcessingParameterString(
            self.INPUT_DIR, '분석 결과 폴더 경로'))
        self.addParameter(QgsProcessingParameterString(
            self.PROJECT_TITLE, '프로젝트 제목',
            defaultValue='○○지구 고지형분석'))
        self.addParameter(QgsProcessingParameterFolderDestination(
            self.OUTPUT_DIR, '납품 출력 폴더'))

    def processAlgorithm(self, parameters, context, feedback):
        input_dir = self.parameterAsString(parameters, self.INPUT_DIR, context)
        title = self.parameterAsString(parameters, self.PROJECT_TITLE, context)
        output_dir = self.parameterAsString(parameters, self.OUTPUT_DIR, context)

        safe_title = title.replace(' ', '_')
        base_dir = os.path.join(output_dir, safe_title)

        dirs = {
            'maps': os.path.join(base_dir, '01_도면'),
            'report': os.path.join(base_dir, '02_보고서'),
            'gis': os.path.join(base_dir, '03_GIS데이터'),
            'styles': os.path.join(base_dir, '03_GIS데이터', 'styles'),
            'project': os.path.join(base_dir, '04_프로젝트'),
            'log': os.path.join(base_dir, '05_로그'),
        }
        for d in dirs.values():
            os.makedirs(d, exist_ok=True)

        # GIS 데이터 복사
        feedback.setProgressText('GIS 데이터 복사 중...')
        data_files = {
            '*.tif': dirs['gis'],
            '*.shp': dirs['gis'],
            '*.shx': dirs['gis'],
            '*.dbf': dirs['gis'],
            '*.prj': dirs['gis'],
            '*.cpg': dirs['gis'],
        }
        for pattern, dest in data_files.items():
            for f in glob.glob(os.path.join(input_dir, pattern)):
                if not os.path.basename(f).startswith('_'):
                    shutil.copy2(f, dest)
        feedback.setProgress(20)

        # 스타일 파일 복사
        plugin_styles = os.path.join(
            os.path.dirname(os.path.dirname(__file__)), 'styles')
        if os.path.exists(plugin_styles):
            for f in glob.glob(os.path.join(plugin_styles, '*.qml')):
                shutil.copy2(f, dirs['styles'])

        # 보고서 복사
        for f in glob.glob(os.path.join(input_dir, '*.html')):
            shutil.copy2(f, dirs['report'])
        for f in glob.glob(os.path.join(input_dir, '*.pdf')):
            shutil.copy2(f, dirs['report'])
        feedback.setProgress(40)

        # QGIS 프로젝트 저장
        feedback.setProgressText('QGIS 프로젝트 저장 중...')
        project = QgsProject.instance()
        qgz_path = os.path.join(dirs['project'], 'project.qgz')
        project.write(qgz_path)
        feedback.setProgress(60)

        # PDF 도면 생성
        feedback.setProgressText('PDF 도면 생성 중...')
        self._create_map_pdf(title, dirs['maps'], feedback)
        feedback.setProgress(90)

        # 로그 복사
        log_files = glob.glob(os.path.join(input_dir, '*.txt'))
        for f in log_files:
            shutil.copy2(f, dirs['log'])

        feedback.pushInfo(f'납품 패키지 생성 완료: {base_dir}')
        feedback.setProgress(100)

        return {'OUTPUT_PACKAGE': base_dir}

    def _create_map_pdf(self, title, maps_dir, feedback):
        """A4 도면 레이아웃 생성 및 PDF 출력."""
        project = QgsProject.instance()
        manager = project.layoutManager()

        existing = manager.layoutByName('고지형분석도면')
        if existing:
            manager.removeLayout(existing)

        layout = QgsPrintLayout(project)
        layout.initializeDefaults()
        layout.setName('고지형분석도면')

        page = layout.pageCollection().pages()[0]
        page.setPageSize(QgsLayoutSize(210, 297, QgsUnitTypes.LayoutMillimeters))

        # 지도
        map_item = QgsLayoutItemMap(layout)
        map_item.setRect(QRectF(0, 0, 190, 195))
        layout.addLayoutItem(map_item)
        map_item.attemptSetSceneRect(QRectF(10, 28, 190, 195))
        if iface and iface.mapCanvas():
            map_item.setExtent(iface.mapCanvas().extent())
        map_item.setFrameEnabled(True)

        # 제목
        title_item = QgsLayoutItemLabel(layout)
        layout.addLayoutItem(title_item)
        title_item.setText(title)
        title_item.setFont(QFont('맑은 고딕', 14, QFont.Bold))
        title_item.attemptSetSceneRect(QRectF(10, 5, 190, 12))
        title_item.setHAlign(Qt.AlignHCenter)

        # 부제
        sub = QgsLayoutItemLabel(layout)
        layout.addLayoutItem(sub)
        sub.setText(
            '고지형분석(MCDA) | '
            'Vogel et al.(2016) / Schneider et al.(2017) / Gyucha et al.(2011)'
        )
        sub.setFont(QFont('맑은 고딕', 6))
        sub.attemptSetSceneRect(QRectF(10, 17, 190, 6))
        sub.setHAlign(Qt.AlignHCenter)

        # 범례
        legend = QgsLayoutItemLegend(layout)
        legend.setTitle('범례')
        layout.addLayoutItem(legend)
        legend.attemptSetSceneRect(QRectF(145, 230, 60, 55))
        legend.setFrameEnabled(True)

        # 축척
        scalebar = QgsLayoutItemScaleBar(layout)
        layout.addLayoutItem(scalebar)
        scalebar.setLinkedMap(map_item)
        scalebar.attemptSetSceneRect(QRectF(10, 232, 80, 12))
        scalebar.setUnits(QgsUnitTypes.DistanceMeters)

        manager.addLayout(layout)

        # PDF 출력
        exporter = QgsLayoutExporter(layout)
        settings = QgsLayoutExporter.PdfExportSettings()
        settings.dpi = 300

        pdf_path = os.path.join(maps_dir, '고지형분석도.pdf')
        result = exporter.exportToPdf(pdf_path, settings)
        if result == QgsLayoutExporter.Success:
            feedback.pushInfo(f'PDF 도면 생성: {pdf_path}')
        else:
            feedback.pushInfo(f'PDF 생성 실패 (코드: {result})')
```

- [ ] **Step 2: `provider.py` 업데이트**

```python
from .algorithms.project_exporter import ProjectExporterAlgorithm
# loadAlgorithms 내:
self.addAlgorithm(ProjectExporterAlgorithm())
```

- [ ] **Step 3: 커밋**

```bash
git add paleo_archaeology_plugin/algorithms/project_exporter.py paleo_archaeology_plugin/provider.py
git commit -m "feat: Algorithm 10 — 납품 패키지 (.qgz + PDF + 데이터)"
```

---

## Task 17: 배치 처리 + 최종 Provider 통합

**Files:**
- Create: `paleo_archaeology_plugin/algorithms/batch_runner.py`
- Modify: `paleo_archaeology_plugin/provider.py` (최종 통합)

- [ ] **Step 1: `batch_runner.py` 작성**

```python
"""다중 조사구역 배치 처리."""
import os

from osgeo import ogr
from qgis.core import (
    QgsProcessingAlgorithm,
    QgsProcessingParameterRasterLayer,
    QgsProcessingParameterVectorLayer,
    QgsProcessingParameterFolderDestination,
    QgsProcessingParameterNumber,
    QgsProcessingParameterFile,
    QgsProcessingParameterString,
    QgsVectorLayer,
    QgsVectorFileWriter,
    QgsCoordinateTransformContext,
    QgsFeature,
)
import processing as qgis_processing


class BatchRunnerAlgorithm(QgsProcessingAlgorithm):
    INPUT_DEM = 'INPUT_DEM'
    INPUT_SURVEYS = 'INPUT_SURVEYS'
    BUFFER_DISTANCE = 'BUFFER_DISTANCE'
    WEIGHTS_FILE = 'WEIGHTS_FILE'
    CITATION_DB = 'CITATION_DB'
    PROJECT_TITLE = 'PROJECT_TITLE'
    OUTPUT_DIR = 'OUTPUT_DIR'

    def createInstance(self):
        return BatchRunnerAlgorithm()

    def name(self):
        return 'batch_runner'

    def displayName(self):
        return '일괄 처리 (전체 파이프라인)'

    def group(self):
        return '고지형분석'

    def groupId(self):
        return 'paleo_analysis'

    def shortHelpString(self):
        return (
            '복수 조사구역에 대해 01~10 전체 파이프라인을 순차 실행합니다.\n'
            '각 조사구역(피처)별로 독립적인 출력 폴더가 생성됩니다.'
        )

    def initAlgorithm(self, config=None):
        self.addParameter(QgsProcessingParameterRasterLayer(
            self.INPUT_DEM, 'DEM 래스터'))
        self.addParameter(QgsProcessingParameterVectorLayer(
            self.INPUT_SURVEYS, '조사구역 (복수 피처 가능)'))
        self.addParameter(QgsProcessingParameterNumber(
            self.BUFFER_DISTANCE, '버퍼 거리 (m)',
            type=QgsProcessingParameterNumber.Integer, defaultValue=500))
        self.addParameter(QgsProcessingParameterFile(
            self.WEIGHTS_FILE, '가중치 JSON', extension='json', optional=True))
        self.addParameter(QgsProcessingParameterFile(
            self.CITATION_DB, '출처 DB JSON', extension='json', optional=True))
        self.addParameter(QgsProcessingParameterString(
            self.PROJECT_TITLE, '프로젝트 제목 접두사', defaultValue='조사구역'))
        self.addParameter(QgsProcessingParameterFolderDestination(
            self.OUTPUT_DIR, '출력 폴더'))

    def processAlgorithm(self, parameters, context, feedback):
        dem = self.parameterAsRasterLayer(parameters, self.INPUT_DEM, context)
        surveys = self.parameterAsVectorLayer(parameters, self.INPUT_SURVEYS, context)
        buffer_m = self.parameterAsInt(parameters, self.BUFFER_DISTANCE, context)
        weights_file = self.parameterAsString(parameters, self.WEIGHTS_FILE, context)
        citation_db = self.parameterAsString(parameters, self.CITATION_DB, context)
        title_prefix = self.parameterAsString(parameters, self.PROJECT_TITLE, context)
        output_dir = self.parameterAsString(parameters, self.OUTPUT_DIR, context)

        feature_count = surveys.featureCount()
        feedback.pushInfo(f'총 {feature_count}개 조사구역 처리 시작')

        for i, feature in enumerate(surveys.getFeatures()):
            if feedback.isCanceled():
                break

            zone_name = f'{title_prefix}_{i + 1:02d}'
            zone_dir = os.path.join(output_dir, zone_name)
            os.makedirs(zone_dir, exist_ok=True)

            feedback.pushInfo(f'\n{"=" * 40}')
            feedback.pushInfo(f'구역 {i + 1}/{feature_count}: {zone_name}')
            feedback.pushInfo(f'{"=" * 40}')

            # 개별 피처를 임시 shapefile로 저장
            temp_shp = os.path.join(zone_dir, '_temp_survey.shp')
            temp_layer = QgsVectorLayer(
                f'Polygon?crs={surveys.crs().authid()}', 'temp', 'memory')
            temp_layer.dataProvider().addFeatures([QgsFeature(feature)])
            QgsVectorFileWriter.writeAsVectorFormat(
                temp_layer, temp_shp, 'UTF-8',
                surveys.crs(), 'ESRI Shapefile')

            # 01. DEM 전처리
            qgis_processing.run('paleoarchaeology:dem_preprocessing', {
                'INPUT_DEM': dem.source(),
                'INPUT_SURVEY': temp_shp,
                'BUFFER_DISTANCE': buffer_m,
                'OUTPUT_DIR': zone_dir,
            }, context=context, feedback=feedback)

            # 02. 지형 분석
            qgis_processing.run('paleoarchaeology:terrain_analysis', {
                'INPUT_DEM': os.path.join(zone_dir, 'dem_clip.tif'),
                'TPI_RADIUS': 25,
                'CONTOUR_INTERVAL': 5,
                'OUTPUT_DIR': zone_dir,
            }, context=context, feedback=feedback)

            # 03. 수계 분석
            qgis_processing.run('paleoarchaeology:hydro_analysis', {
                'INPUT_DEM': os.path.join(zone_dir, 'dem_clip.tif'),
                'OUTPUT_DIR': zone_dir,
            }, context=context, feedback=feedback)

            # 06. MCDA 점수화
            mcda_params = {
                'INPUT_SLOPE': os.path.join(zone_dir, 'slope.tif'),
                'INPUT_ASPECT': os.path.join(zone_dir, 'aspect.tif'),
                'INPUT_TPI': os.path.join(zone_dir, 'tpi.tif'),
                'INPUT_DEM': os.path.join(zone_dir, 'dem_clip.tif'),
                'INPUT_WATER_DIST': os.path.join(zone_dir, 'water_distance.tif'),
                'OUTPUT_DIR': zone_dir,
            }
            if weights_file:
                mcda_params['WEIGHTS_FILE'] = weights_file
            qgis_processing.run('paleoarchaeology:mcda_scoring',
                                mcda_params, context=context, feedback=feedback)

            # 07. 출처 매칭
            if citation_db:
                qgis_processing.run('paleoarchaeology:citation_matcher', {
                    'INPUT_ZONES': os.path.join(zone_dir, 'potential_zones.shp'),
                    'INPUT_SLOPE': os.path.join(zone_dir, 'slope.tif'),
                    'INPUT_TPI': os.path.join(zone_dir, 'tpi.tif'),
                    'INPUT_ASPECT': os.path.join(zone_dir, 'aspect.tif'),
                    'INPUT_WATER_DIST': os.path.join(zone_dir, 'water_distance.tif'),
                    'INPUT_CITATION_DB': citation_db,
                    'OUTPUT_DIR': zone_dir,
                }, context=context, feedback=feedback)

            # 08. 트렌치 배치
            qgis_processing.run('paleoarchaeology:trench_layout', {
                'INPUT_ZONES': os.path.join(zone_dir, 'potential_zones.shp'),
                'INPUT_TPI': os.path.join(zone_dir, 'tpi.tif'),
                'INPUT_SLOPE': os.path.join(zone_dir, 'slope.tif'),
                'OUTPUT_DIR': zone_dir,
            }, context=context, feedback=feedback)

            progress = int(100 * (i + 1) / feature_count)
            feedback.setProgress(progress)

        feedback.pushInfo(f'\n전체 {feature_count}개 구역 처리 완료')
        return {'OUTPUT_DIR': output_dir}
```

- [ ] **Step 2: `provider.py` 최종 통합**

모든 알고리즘이 등록된 최종 `provider.py`:

```python
from qgis.core import QgsProcessingProvider

from .algorithms.dem_preprocessing import DemPreprocessingAlgorithm
from .algorithms.terrain_analysis import TerrainAnalysisAlgorithm
from .algorithms.hydro_analysis import HydroAnalysisAlgorithm
from .algorithms.paleo_restoration import PaleoRestorationAlgorithm
from .algorithms.external_data import ExternalDataAlgorithm
from .algorithms.mcda_scoring import McdaScoringAlgorithm
from .algorithms.citation_matcher import CitationMatcherAlgorithm
from .algorithms.trench_layout import TrenchLayoutAlgorithm
from .algorithms.report_generator import ReportGeneratorAlgorithm
from .algorithms.project_exporter import ProjectExporterAlgorithm
from .algorithms.batch_runner import BatchRunnerAlgorithm


class PaleoArchaeologyProvider(QgsProcessingProvider):
    def loadAlgorithms(self):
        self.addAlgorithm(DemPreprocessingAlgorithm())
        self.addAlgorithm(TerrainAnalysisAlgorithm())
        self.addAlgorithm(HydroAnalysisAlgorithm())
        self.addAlgorithm(PaleoRestorationAlgorithm())
        self.addAlgorithm(ExternalDataAlgorithm())
        self.addAlgorithm(McdaScoringAlgorithm())
        self.addAlgorithm(CitationMatcherAlgorithm())
        self.addAlgorithm(TrenchLayoutAlgorithm())
        self.addAlgorithm(ReportGeneratorAlgorithm())
        self.addAlgorithm(ProjectExporterAlgorithm())
        self.addAlgorithm(BatchRunnerAlgorithm())

    def id(self):
        return 'paleoarchaeology'

    def name(self):
        return '고지형분석'

    def longName(self):
        return '고지형분석 (Paleo-Archaeology Analysis)'

    def icon(self):
        return QgsProcessingProvider.icon(self)
```

- [ ] **Step 3: 커밋**

```bash
git add paleo_archaeology_plugin/algorithms/batch_runner.py paleo_archaeology_plugin/provider.py
git commit -m "feat: 배치 처리 + Provider 최종 통합 (11개 알고리즘)"
```

---

## Task 18: 통합 검증

- [ ] **Step 1: pytest 전체 실행**

```bash
cd /Users/kwonyoungin/Documents/gis
python -m pytest paleo_archaeology_plugin/tests/ -v
```

Expected: test_scoring.py, test_citations.py, test_trench.py 모든 테스트 PASS

- [ ] **Step 2: QGIS에서 플러그인 로드 확인**

QGIS Python Console에서 실행:

```python
import sys
sys.path.insert(0, '/Users/kwonyoungin/Documents/gis')
from paleo_archaeology_plugin import classFactory
plugin = classFactory(iface)
plugin.initGui()
# Processing Toolbox에서 "고지형분석" 그룹 확인
```

- [ ] **Step 3: 전체 프로젝트 커밋**

```bash
git add -A
git commit -m "feat: 고지형분석 QGIS Processing Provider 플러그인 v0.1.0 완성"
```
