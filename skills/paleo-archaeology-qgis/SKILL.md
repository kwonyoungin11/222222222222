---
name: paleo-archaeology-qgis
description: Use when setting up, installing, or running the 고지형분석 (paleotopographic archaeology) QGIS plugin on any OS (Windows/macOS/Linux). Covers QGIS installation, plugin deployment, pipeline execution, and troubleshooting.
---

# 고지형분석 QGIS 플러그인 설치 및 실행

문화재 지표조사용 고지형분석 QGIS Processing Provider 플러그인을 설치하고 실행하는 가이드.

## 플러그인 개요

11개 Processing 알고리즘으로 구성된 QGIS 플러그인:

| 알고리즘 | ID | 기능 |
|---------|-----|------|
| 01. DEM 전처리 | `dem_preprocessing` | 클리핑, EPSG:5186 변환, 버퍼 |
| 02. 지형 분석 | `terrain_analysis` | 경사도, 향, TPI, 음영기복, 등고선 |
| 03. 수계 분석 | `hydro_analysis` | 수계망 추출, 수계 거리 래스터 |
| 04. 고지형 복원 | `paleo_restoration` | 지질도 기반 충적층 식별 |
| 05. 외부 데이터 | `external_data` | 기존 유적 오버레이, 토양도 |
| 06. MCDA 점수화 | `mcda_scoring` | 논문 기반 가중치 점수화 |
| 07. 출처 매칭 | `citation_matcher` | 조건→논문→근거 문장 |
| 08. 트렌치 배치 | `trench_layout` | 격자 + 핵심지점 |
| 09. 보고서 생성 | `report_generator` | Jinja2 HTML 보고서 |
| 10. 납품 패키지 | `project_exporter` | .qgz + PDF + 데이터 |
| 일괄 처리 | `batch_runner` | 다중 조사구역 파이프라인 |

## OS별 QGIS 설치

### Windows

```powershell
# OSGeo4W 설치 (권장)
winget install OSGeo.OSGeo4W
# 또는 https://qgis.org/download/ 에서 Standalone Installer 다운로드

# QGIS 설치 경로 확인
where qgis_process
# 보통: C:\Program Files\QGIS 3.x\bin\qgis_process-qgis.bat
# 또는: C:\OSGeo4W\bin\qgis_process-qgis.bat
```

### macOS

```bash
brew install --cask qgis
# qgis_process 경로: /Applications/QGIS*.app/Contents/MacOS/qgis_process
```

### Linux

```bash
sudo apt install qgis qgis-plugin-grass
# qgis_process 경로: /usr/bin/qgis_process
```

## 플러그인 설치

### 플러그인 디렉토리 경로

| OS | 경로 |
|----|------|
| **Windows** | `%APPDATA%\QGIS\QGIS3\profiles\default\python\plugins\` |
| **macOS (QGIS 3.x)** | `~/Library/Application Support/QGIS/QGIS3/profiles/default/python/plugins/` |
| **macOS (QGIS 4.x)** | `~/Library/Application Support/QGIS/QGIS4/profiles/default/python/plugins/` |
| **Linux** | `~/.local/share/QGIS/QGIS3/profiles/default/python/plugins/` |

### 설치 명령

**Windows (PowerShell):**
```powershell
$PLUGIN_SRC = "C:\path\to\paleo_archaeology_plugin"
$PLUGIN_DST = "$env:APPDATA\QGIS\QGIS3\profiles\default\python\plugins\paleo_archaeology_plugin"
if (Test-Path $PLUGIN_DST) { Remove-Item -Recurse $PLUGIN_DST }
Copy-Item -Recurse $PLUGIN_SRC $PLUGIN_DST
```

**macOS/Linux:**
```bash
PLUGIN_SRC="/path/to/paleo_archaeology_plugin"
# QGIS 버전에 맞는 경로 선택 (QGIS3 또는 QGIS4)
PLUGIN_DIR="$HOME/Library/Application Support/QGIS/QGIS4/profiles/default/python/plugins"
mkdir -p "$PLUGIN_DIR"
ln -sf "$PLUGIN_SRC" "$PLUGIN_DIR/paleo_archaeology_plugin"
```

### 플러그인 활성화

```bash
# qgis_process로 활성화
QGIS_PLUGINPATH="<플러그인 디렉토리>" qgis_process plugins enable paleo_archaeology_plugin

# 활성화 확인 (* 표시 = 로드됨)
QGIS_PLUGINPATH="<플러그인 디렉토리>" qgis_process plugins list
```

**Windows에서:**
```powershell
$env:QGIS_PLUGINPATH = "$env:APPDATA\QGIS\QGIS3\profiles\default\python\plugins"
& "C:\Program Files\QGIS 3.x\bin\qgis_process-qgis.bat" plugins enable paleo_archaeology_plugin
```

## 필수 입력 데이터

| 데이터 | 형식 | 출처 | 좌표계 |
|--------|------|------|--------|
| **DEM** | GeoTIFF (.tif) | 국토지리정보원 map.ngii.go.kr | EPSG:5186 |
| **조사구역** | Shapefile (.shp) | 사용자 작성 (폴리곤) | EPSG:5186 |

### 선택 입력

| 데이터 | 출처 |
|--------|------|
| 기존 유적 (.shp) | 국가유산청 GIS gis-heritage.go.kr |
| 지질도 (.shp) | 지질자원연구원 |
| 토양도 (.shp) | 흙토람 soil.rda.go.kr |

## CLI 파이프라인 실행 (qgis_process)

`qgis_process`로 QGIS GUI 없이 전체 파이프라인을 CLI에서 실행할 수 있다.

### 환경변수 설정

```bash
# macOS
export QGIS_PLUGINPATH="$HOME/Library/Application Support/QGIS/QGIS4/profiles/default/python/plugins"
export QP=/Applications/QGIS-final-4_0_0.app/Contents/MacOS/qgis_process

# Linux
export QGIS_PLUGINPATH="$HOME/.local/share/QGIS/QGIS3/profiles/default/python/plugins"
export QP=qgis_process
```

```powershell
# Windows
$env:QGIS_PLUGINPATH = "$env:APPDATA\QGIS\QGIS3\profiles\default\python\plugins"
$QP = "C:\Program Files\QGIS 3.x\bin\qgis_process-qgis.bat"
```

### 단계별 실행

각 단계의 출력 결과에서 `OUTPUT_*` 경로를 다음 단계 입력으로 사용한다.

```bash
BASE=/path/to/project
OUT=$BASE/output
mkdir -p "$OUT"

# 01. DEM 전처리
$QP run paleoarchaeology:dem_preprocessing \
  --INPUT_DEM="$BASE/dem.tif" \
  --INPUT_SURVEY="$BASE/survey_area.shp" \
  --BUFFER_DISTANCE=500 \
  --OUTPUT_DIR="$OUT"

# 02. 지형 분석 (OUTPUT_DEM_CLIP 경로를 이전 단계 결과에서 확인)
$QP run paleoarchaeology:terrain_analysis \
  --INPUT_DEM="$OUT/dem_clipped_5186.tif" \
  --TPI_RADIUS=25 \
  --CONTOUR_INTERVAL=5 \
  --OUTPUT_DIR="$OUT"

# 03. 수계 분석
$QP run paleoarchaeology:hydro_analysis \
  --INPUT_DEM="$OUT/dem_clipped_5186.tif" \
  --OUTPUT_DIR="$OUT"

# 06. MCDA 점수화
$QP run paleoarchaeology:mcda_scoring \
  --INPUT_SLOPE="$OUT/slope.tif" \
  --INPUT_ASPECT="$OUT/aspect.tif" \
  --INPUT_TPI="$OUT/tpi.tif" \
  --INPUT_DEM="$OUT/dem_clipped_5186.tif" \
  --INPUT_WATER_DIST="$OUT/water_distance.tif" \
  --WEIGHTS_FILE="$BASE/paleo_archaeology_plugin/data/weights_prehistoric.json" \
  --OUTPUT_DIR="$OUT"

# 07. 출처 매칭
$QP run paleoarchaeology:citation_matcher \
  --INPUT_ZONES="$OUT/potential_zones.shp" \
  --INPUT_SLOPE="$OUT/slope.tif" \
  --INPUT_TPI="$OUT/tpi.tif" \
  --INPUT_ASPECT="$OUT/aspect.tif" \
  --INPUT_WATER_DIST="$OUT/water_distance.tif" \
  --INPUT_CITATION_DB="$BASE/paleo_archaeology_plugin/data/citation_db.json" \
  --OUTPUT_DIR="$OUT"

# 08. 트렌치 배치
$QP run paleoarchaeology:trench_layout \
  --INPUT_ZONES="$OUT/potential_zones.shp" \
  --INPUT_TPI="$OUT/tpi.tif" \
  --INPUT_SLOPE="$OUT/slope.tif" \
  --GRADE1_SPACING=20 \
  --GRADE2_SPACING=40 \
  --TRENCH_WIDTH=5 \
  --TRENCH_LENGTH=20 \
  --OUTPUT_DIR="$OUT"

# 09. 보고서 생성
$QP run paleoarchaeology:report_generator \
  --INPUT_EVIDENCE="$OUT/evidence_report.json" \
  --INPUT_WEIGHTS="$BASE/paleo_archaeology_plugin/data/weights_prehistoric.json" \
  --PROJECT_TITLE="○○지구 고지형분석" \
  --OUTPUT_DIR="$OUT"
```

### Windows PowerShell 전체 파이프라인

```powershell
$BASE = "C:\Users\user\Documents\gis"
$OUT = "$BASE\output"
New-Item -ItemType Directory -Force -Path $OUT

& $QP run paleoarchaeology:dem_preprocessing `
  --INPUT_DEM="$BASE\dem.tif" `
  --INPUT_SURVEY="$BASE\survey_area.shp" `
  --BUFFER_DISTANCE=500 `
  --OUTPUT_DIR="$OUT"

& $QP run paleoarchaeology:terrain_analysis `
  --INPUT_DEM="$OUT\dem_clipped_5186.tif" `
  --TPI_RADIUS=25 `
  --CONTOUR_INTERVAL=5 `
  --OUTPUT_DIR="$OUT"

& $QP run paleoarchaeology:hydro_analysis `
  --INPUT_DEM="$OUT\dem_clipped_5186.tif" `
  --OUTPUT_DIR="$OUT"

& $QP run paleoarchaeology:mcda_scoring `
  --INPUT_SLOPE="$OUT\slope.tif" `
  --INPUT_ASPECT="$OUT\aspect.tif" `
  --INPUT_TPI="$OUT\tpi.tif" `
  --INPUT_DEM="$OUT\dem_clipped_5186.tif" `
  --INPUT_WATER_DIST="$OUT\water_distance.tif" `
  --WEIGHTS_FILE="$BASE\paleo_archaeology_plugin\data\weights_prehistoric.json" `
  --OUTPUT_DIR="$OUT"

& $QP run paleoarchaeology:citation_matcher `
  --INPUT_ZONES="$OUT\potential_zones.shp" `
  --INPUT_SLOPE="$OUT\slope.tif" `
  --INPUT_TPI="$OUT\tpi.tif" `
  --INPUT_ASPECT="$OUT\aspect.tif" `
  --INPUT_WATER_DIST="$OUT\water_distance.tif" `
  --INPUT_CITATION_DB="$BASE\paleo_archaeology_plugin\data\citation_db.json" `
  --OUTPUT_DIR="$OUT"

& $QP run paleoarchaeology:trench_layout `
  --INPUT_ZONES="$OUT\potential_zones.shp" `
  --INPUT_TPI="$OUT\tpi.tif" `
  --INPUT_SLOPE="$OUT\slope.tif" `
  --OUTPUT_DIR="$OUT"

& $QP run paleoarchaeology:report_generator `
  --INPUT_EVIDENCE="$OUT\evidence_report.json" `
  --INPUT_WEIGHTS="$BASE\paleo_archaeology_plugin\data\weights_prehistoric.json" `
  --PROJECT_TITLE="OO지구 고지형분석" `
  --OUTPUT_DIR="$OUT"
```

## QGIS GUI에서 실행

QGIS GUI에서 사용할 경우 Python Console에서 플러그인을 수동 등록해야 할 수 있다:

```python
from qgis.core import QgsApplication
from paleo_archaeology_plugin.provider import PaleoArchaeologyProvider
prov = PaleoArchaeologyProvider()
QgsApplication.processingRegistry().addProvider(prov)
```

이후 **Processing → Toolbox** 에서 "고지형분석" 그룹의 알고리즘 사용.

## 산출물 구조

```
output/
├── dem_clipped_5186.tif        # 클리핑된 DEM
├── slope.tif                    # 경사도
├── aspect.tif                   # 사면향
├── tpi.tif                      # TPI
├── hillshade.tif                # 음영기복
├── contour.shp                  # 등고선
├── water_distance.tif           # 수계 거리
├── stream_network.shp           # 수계망
├── archaeological_score.tif     # 유적잠재력 점수 (0-100)
├── potential_zones.shp          # 등급별 구역 폴리곤
├── evidence_report.json         # 구역별 논문 출처 매칭
├── trench_layout.shp            # 트렌치 배치
└── 고지형분석_보고서.html         # 자동 생성 보고서
```

## 등급 분류

| 등급 | 점수 | 의미 | 색상 |
|------|------|------|------|
| 1 | 75-100 | 시굴조사 강력 권고 | 빨강 #DC1E1E |
| 2 | 55-75 | 시굴조사 권고 | 주황 #FF8C00 |
| 3 | 35-55 | 주의 관찰 | 노랑 #FFFF00 |
| 4 | 0-35 | 가능성 낮음 | 투명 |

## MCDA 가중치 (논문 출처)

| 변수 | 가중치 | 출처 |
|------|--------|------|
| 경사도 | 30% | Vogel et al. 2016, doi:10.1002/gea.21560 |
| TPI | 25% | Schneider et al. 2017, doi:10.1002/arp.1571 |
| 수계 거리 | 20% | Gyucha et al. 2011, doi:10.1002/gea.20348 |
| 사면향 | 15% | Legg & Anderton 2010, doi:10.1002/gea.20335 |
| 상대 표고 | 10% | — |

가중치 조정: `paleo_archaeology_plugin/data/weights_prehistoric.json` 편집

## 트러블슈팅

| 문제 | 해결 |
|------|------|
| `Algorithm not found` | `QGIS_PLUGINPATH` 환경변수 확인, `qgis_process plugins enable` 재실행 |
| `saga:flowaccumulationtopdown not found` | SAGA 미설치 — hydro_analysis는 numpy D8 방식으로 대체됨 |
| QGIS GUI에서 플러그인 빨간색 | `metadata.txt`에 `hasProcessingProvider=yes` 확인, 플러그인 루트에 위치 확인 |
| QGIS GUI에서 "고지형분석" 안 보임 | Python Console에서 `PaleoArchaeologyProvider` 수동 등록 |
| `ModuleNotFoundError: paleo_archaeology_plugin` | 심볼릭 링크/복사 경로 확인, QGIS 버전별 plugins 디렉토리 확인 |
| Windows 경로 오류 | 백슬래시 `\` 사용, 경로에 한글/공백 없는지 확인 |
| CRS 불일치 | 모든 입력 데이터를 EPSG:5186으로 통일 |
