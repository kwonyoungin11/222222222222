# 고지형분석 QGIS Processing Provider 플러그인 설계서

**작성일:** 2026-04-06
**프로젝트:** 문화재 지표조사용 고지형분석 자동화 시스템
**접근 방식:** QGIS Processing Provider 플러그인
**대상 시대:** 선사시대 (구석기~청동기)

---

## 1. 목적

문화재 지표조사 후 시굴조사 필요 구역을 **논문 출처 기반의 정량적 근거**와 함께 자동으로 도출하는 QGIS 플러그인을 개발한다.

### 핵심 요구사항

- 지형 분석 → MCDA 점수화 → 시굴 의견 생성까지 자동화
- 모든 분석 근거에 **DOI 검증된 논문 출처** 포함
- 납품 가능한 수준의 **도면(PDF) + 보고서 + QGIS 프로젝트(.qgz)** 산출
- 다중 조사구역 배치 처리 지원

### 사용자

- 주 사용자: GIS/고고학 전문가 (본인)
- 산출물 수신자: 외부 발주처 (납품)

---

## 2. 전체 아키텍처

### 플러그인 디렉토리 구조

```
paleo_archaeology_plugin/
├── __init__.py                    # QGIS 플러그인 등록
├── plugin.py                     # Provider 등록/해제
├── provider.py                   # Processing Provider 정의
├── algorithms/
│   ├── 01_dem_preprocessing.py   # DEM 전처리
│   ├── 02_terrain_analysis.py    # 지형 분석
│   ├── 03_hydro_analysis.py      # 수계 분석
│   ├── 04_paleo_restoration.py   # 고지형 복원 (충적층 식별)
│   ├── 05_external_data.py       # 외부 데이터 연계
│   ├── 06_mcda_scoring.py        # MCDA 점수화
│   ├── 07_citation_matcher.py    # 출처 매칭
│   ├── 08_trench_layout.py       # 트렌치 배치
│   ├── 09_report_generator.py    # 보고서 생성
│   ├── 10_project_exporter.py    # 납품 패키지 내보내기
│   └── batch_runner.py           # 다중 구역 배치 처리
├── data/
│   ├── citation_db.json          # 논문-조건 태깅 데이터베이스
│   └── weights_prehistoric.json  # 선사시대 MCDA 가중치
├── templates/
│   ├── report_template.html      # Jinja2 보고서 템플릿
│   ├── map_layout.qpt            # QGIS 인쇄 레이아웃 템플릿
│   └── trench_style.qml          # 트렌치 레이어 스타일
├── styles/
│   ├── score_raster.qml          # 점수 래스터 스타일
│   ├── potential_zones.qml       # 고가능성 구역 스타일
│   ├── alluvial_zone.qml         # 충적층 구역 스타일
│   └── terrain_layers.qml        # 지형 분석 레이어 스타일
├── resources/
│   ├── icon.png
│   └── metadata.txt              # QGIS 플러그인 메타데이터
└── tests/
    ├── test_terrain.py
    ├── test_scoring.py
    └── test_citation.py
```

### 워크플로우

```
DEM(.tif) + 조사구역(.shp) 입력
  → 01. DEM 전처리 (클리핑, EPSG:5186 변환, 버퍼)
  → 02. 지형 분석 (경사도, 향, TPI, 곡률, 음영기복, 등고선)
  → 03. 수계 분석 (수계망 추출, 거리 래스터)
  → 04. 고지형 복원 (지질도 기반 충적층 구역 식별)
  → 05. 외부 데이터 연계 (기존 유적 오버레이, 지질도/토양도)
  → 06. MCDA 점수화 (선사시대 가중치 적용)
  → 07. 출처 매칭 (조건→논문→근거 문장 자동 생성)
  → 08. 트렌치 배치 (격자 + 핵심지점)
  → 09. 보고서 생성 (HTML→PDF)
  → 10. 납품 패키지 (.qgz + PDF + 데이터)
```

각 알고리즘은 **독립 실행 가능**하며, QGIS Processing Modeler에서 **일괄 파이프라인**으로 연결할 수 있다.

---

## 3. 알고리즘 상세

### 01. DEM 전처리 (`dem_preprocessing.py`)

| 항목 | 내용 |
|------|------|
| **입력** | DEM 래스터(.tif), 조사구역 벡터(.shp), 버퍼 거리(m, 기본 500) |
| **처리** | 버퍼 생성 → DEM 클리핑 → CRS 자동 감지 및 EPSG:5186 변환 → 해상도 로그 기록 |
| **출력** | `dem_clip.tif`, `survey_buffered.shp` |
| **QGIS 알고리즘** | `gdal:cliprasterbymasklayer`, `native:reprojectlayer` |

### 02. 지형 분석 (`terrain_analysis.py`)

| 래스터 | QGIS 알고리즘 | 용도 |
|--------|--------------|------|
| 경사도(°) | `gdal:slope` | 완경사면 식별 (3-8° 최적) |
| 향(°) | `gdal:aspect` | 남향 선호도 |
| 음영기복 | `gdal:hillshade` | 도면 배경 |
| TPI | `saga:topographicpositionindex` | 미고지/곡부 분류 |
| 곡률(plan/profile) | `saga:slopeaspectcurvature` | 지형 형태 파악 |
| 등고선 | `gdal:contour` (5m 간격) | 도면 표현 |

| 항목 | 내용 |
|------|------|
| **입력** | `dem_clip.tif` |
| **출력** | `slope.tif`, `aspect.tif`, `hillshade.tif`, `tpi.tif`, `curvature_plan.tif`, `curvature_profile.tif`, `contour.shp` |

### 03. 수계 분석 (`hydro_analysis.py`)

| 항목 | 내용 |
|------|------|
| **입력** | `dem_clip.tif` |
| **처리** | DEM fill sinks → 유향(flow direction) → 유량(flow accumulation) → 임계값 기반 수계망 추출 → 유클리디안 거리 래스터 생성 |
| **출력** | `stream_network.shp`, `water_distance.tif` |
| **QGIS 알고리즘** | `saga:fillsinksxxlwangliu`, `saga:channelnetworkanddrainagebasins`, `gdal:proximity` |

### 04. 고지형 복원 (`paleo_restoration.py`)

| 항목 | 내용 |
|------|------|
| **입력** | `dem_clip.tif`, 지질도(.shp, 사용자 사전 준비). 지질도는 여기서 클리핑 후 05단계에서 재사용 |
| **처리** | 지질도에서 충적층(Qa) 분류 추출 → 조사구역 내 충적층 분포 구역 폴리곤 생성 → 시추 데이터가 있는 경우 선택적으로 퇴적 두께 보정 가능 |
| **출력** | `alluvial_zone.shp`, (선택) `paleo_dem.tif` |
| **출처** | Zwertvaegher et al. (2013) |

충적층 두께는 실제 시추 없이 알 수 없으므로, 기본적으로 **충적층 분포 구역 식별 및 플래그 표기**만 수행한다. 시추 데이터가 있는 경우에만 보정 DEM을 생성한다.

보고서 근거 문장:
> "해당 구역은 지질도상 충적층(Qa) 분포 구역으로, 현 지형 분석 결과와 실제 고지형이 상이할 수 있음. 시굴조사 시 기반층 확인 필요"

### 05. 외부 데이터 연계 (`external_data.py`)

#### A) 기존 유적 오버레이

| 항목 | 내용 |
|------|------|
| **입력** | 조사구역, 기존 유적 데이터(.shp, 국가유산청 GIS에서 사전 다운로드), 검색 반경(기본 1km) |
| **처리** | 반경 내 유적 필터링 → 선사시대 필터 → 유적 포인트 레이어 생성 → 조사구역과의 거리 계산 |
| **출력** | `nearby_sites.shp` (속성: 유적명, 시대, 유형, 거리) |

#### B) 지질도/토양도 연계

| 항목 | 내용 |
|------|------|
| **입력** | 조사구역, 지질도(.shp), 토양도(.shp) — 모두 사용자 사전 준비 |
| **처리** | 조사구역으로 클리핑 → 지질/토양 분류 속성 추출 → 04단계 충적층 식별에 활용 |
| **출력** | `geology_clip.shp`, `soil_clip.shp` |

### 06. MCDA 점수화 (`mcda_scoring.py`)

#### 선사시대 가중치

| 변수 | 가중치 | 최적 범위 | 출처 |
|------|--------|----------|------|
| 경사도 | 30% | 3-8° | Vogel et al. 2016 |
| TPI | 25% | 양수 (미고지) | Schneider et al. 2017 |
| 수계 거리 | 20% | 100-300m | Gyucha et al. 2011 |
| 향 | 15% | 남~남동향 (135-225°) | Legg & Anderton 2010 |
| 표고 | 10% | 상대 표고 중간 | — |

가중치는 `weights_prehistoric.json`에서 프로젝트별 조정 가능.

#### 보조 변수 (가산)

| 변수 | 가산 점수 | 조건 |
|------|----------|------|
| 기존 유적 근접도 | +5~15점 | 반경 내 동일 시대 유적 존재 |
| 충적층 구역 | 플래그 | 별도 표기 (점수 미반영) |
| 지질/토양 적합도 | +5~10점 | 유적 보존에 유리한 토양 |

#### 등급 분류

| 등급 | 점수 | 색상 | 의미 |
|------|------|------|------|
| 1등급 | 75-100 | 빨강 | 시굴조사 강력 권고 |
| 2등급 | 55-75 | 주황 | 시굴조사 권고 |
| 3등급 | 35-55 | 노랑 | 주의 관찰 |
| 4등급 | 0-35 | 투명 | 가능성 낮음 |

| 항목 | 내용 |
|------|------|
| **입력** | 02~05 단계 모든 래스터/벡터 |
| **출력** | `archaeological_score.tif`, `potential_zones.shp` (등급별 폴리곤) |

### 07. 출처 매칭 (`citation_matcher.py`)

| 항목 | 내용 |
|------|------|
| **입력** | `potential_zones.shp` (1·2등급), `citation_db.json` |
| **처리** | 각 구역의 지형 조건 분석 → 조건에 매칭되는 논문·사례 검색 → 구역별 근거 문장 생성 |
| **출력** | `evidence_report.json` |

#### `citation_db.json` 구조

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
      "sentence": "경사도 3-8°, 수계 300m 이내의 완경사 미고지는 청동기시대 취락 입지의 핵심 조건으로, 보성강 유역 조사에서 동일 조건의 취락 12개소가 확인됨 (Kim & Ahn 2023, doi:10.1111/arcm.12856)"
    }
  ]
}
```

- 1·2등급 구역에 대해서만 매칭 수행
- 복수 조건이 동시에 매칭되면 모든 관련 출처를 포함
- 매칭되는 출처가 없는 경우 일반적 지형 분석 근거 문장으로 대체

### 08. 트렌치 배치 (`trench_layout.py`)

| 항목 | 내용 |
|------|------|
| **입력** | `potential_zones.shp` (1·2등급), DEM 파생 래스터 |
| **출력** | `trench_layout.shp` (트렌치 폴리곤 + 유형/근거 속성) |

#### 격자 배치

| 등급 | 트렌치 크기 | 간격 |
|------|-----------|------|
| 1등급 | 5m × 20m | 20m |
| 2등급 | 5m × 20m | 40m |

#### 핵심지점 추가 트렌치

| 지형 조건 | 선정 기준 | 근거 |
|----------|----------|------|
| 미고지 정상부 | TPI 극대점 | 취락 중심부 가능성 |
| 사면→평탄 전환부 | 경사 변환점 | 생활면 경계 |
| 수계 합류점 근접부 | 수계 합류 200m 이내 | 수자원 접근성 |

트렌치 폴리곤에는 유형(격자/핵심지점) 및 배치 근거 속성을 포함한다.

### 09. 보고서 생성 (`report_generator.py`)

| 항목 | 내용 |
|------|------|
| **입력** | 모든 이전 단계 결과 |
| **처리** | Jinja2 템플릿 → HTML → PDF 변환 |
| **출력** | `고지형분석_보고서.pdf` |

#### 보고서 목차

```
1. 조사 개요
   - 프로젝트명, 위치, 면적, 좌표계
2. 분석 방법론
   - 사용 변수, 가중치, 각 가중치의 논문 출처
3. 지형 분석 결과
   - 도면 삽입: 경사도, TPI, 수계 분석도
4. 충적층 분포 현황
   - 지질도 기반 충적층 구역 표시
5. 주변 기존 유적 현황
   - 반경 내 유적 목록 + 분포도
6. 고고학적 가능성 평가
   - 등급별 면적, 분포도
   - 점수 분포 히스토그램
7. 구역별 상세 근거
   - 각 1·2등급 구역의 지형 조건
   - 매칭된 논문 출처 및 사례
   - 유사 사례 유적 정보
8. 시굴조사 의견
   - 시굴 필요 구역 및 사유
   - 트렌치 배치도
   - 예상 유적 유형 (취락, 고인돌, 패총 등)
9. 참고문헌
   - 본문에 인용된 모든 논문 (DOI 포함)
```

### 10. 납품 패키지 (`project_exporter.py`)

| 항목 | 내용 |
|------|------|
| **입력** | 모든 이전 단계 결과 |
| **출력** | 납품 폴더 일체 |

#### 납품 폴더 구조

```
output/○○지구_고지형분석/
├── 01_도면/
│   ├── 고지형분석도.pdf          (A4, 300DPI)
│   ├── 점수분포도.pdf
│   └── 트렌치배치도.pdf
├── 02_보고서/
│   └── 고지형분석_보고서.pdf
├── 03_GIS데이터/
│   ├── dem_clip.tif
│   ├── slope.tif
│   ├── tpi.tif
│   ├── archaeological_score.tif
│   ├── potential_zones.shp
│   ├── trench_layout.shp
│   ├── nearby_sites.shp
│   ├── alluvial_zone.shp
│   ├── stream_network.shp
│   ├── contour.shp
│   └── styles/ (*.qml)
├── 04_프로젝트/
│   └── project.qgz
└── 05_로그/
    └── analysis_log.txt
```

QGIS 프로젝트(.qgz)에는 모든 레이어가 스타일 적용된 상태로 저장되며, 상대 경로를 사용하여 폴더 이동 시에도 동작한다.

---

## 4. 다중 조사구역 배치 처리 (`batch_runner.py`)

| 항목 | 내용 |
|------|------|
| **입력** | 복수 조사구역이 포함된 벡터(.shp), DEM, 외부 데이터 |
| **처리** | 각 조사구역(피처)별로 01~10 파이프라인 순차 실행 → 구역별 독립 출력 폴더 생성 |
| **출력** | 구역별 납품 폴더 + 종합 요약 보고서 |

---

## 5. 데이터 입력 요구사항

### 필수 입력

| 데이터 | 형식 | 출처 | 비고 |
|--------|------|------|------|
| DEM | GeoTIFF (.tif) | 국토지리정보원 (map.ngii.go.kr) | 1m 또는 5m 해상도, EPSG:5186 |
| 조사구역 | Shapefile (.shp) | 사용자 작성 | 폴리곤, EPSG:5186 |

### 선택 입력 (사전 다운로드)

| 데이터 | 형식 | 출처 | 비고 |
|--------|------|------|------|
| 기존 유적 | Shapefile (.shp) | 국가유산청 GIS (gis-heritage.go.kr) | 포인트/폴리곤 |
| 지질도 | Shapefile (.shp) | 지질자원연구원 | 1:50,000 또는 1:250,000 |
| 토양도 | Shapefile (.shp) | 흙토람 (soil.rda.go.kr) | — |
| 시추 데이터 | CSV/Shapefile | 사용자 보유 | 충적층 보정용 (선택) |

---

## 6. 기술 스택

| 항목 | 기술 |
|------|------|
| 플랫폼 | QGIS 3.28+ (LTR) |
| 언어 | Python 3.9+ |
| GIS 엔진 | GDAL, SAGA, GRASS (QGIS 내장) |
| 보고서 | Jinja2 → HTML → PDF (weasyprint 또는 QGIS 레이아웃) |
| 데이터 | JSON (출처 DB, 가중치), QML (스타일), QPT (레이아웃) |
| 테스트 | pytest + 샘플 DEM |

---

## 7. 논문 출처 체계

모든 분석 근거는 `고지형분석_논문목록.md`에 수록된 **DOI 검증 완료** 논문으로 뒷받침한다.

### 핵심 인용 논문

| 변수/방법 | 논문 | DOI |
|----------|------|-----|
| 경사도 가중치 | Vogel et al. 2016 | Geoarchaeology |
| TPI 가중치 | Schneider et al. 2017 | Archaeological Prospection |
| 향 가중치 | Legg & Anderton 2010 | — |
| 수계 거리 가중치 | Gyucha et al. 2011 | Geoarchaeology |
| 충적층 보정 | Zwertvaegher et al. 2013 | Geoarchaeology |
| 한국 사례 (보성강) | Kim & Ahn 2023 | Archaeometry |
| 한국 사례 (봉황동) | Jeon et al. 2022 | — |
| 고수계 복원 | Jon et al. 2023 | Archaeometry |

전체 논문 목록은 프로젝트 내 `고지형분석_논문목록.md` 참조.

---

## 8. 제약 사항 및 한계

1. **충적층 복원의 한계:** 실제 시추 데이터 없이는 정확한 고지형 복원이 불가능하며, 지질도 기반 충적층 구역 식별만 수행
2. **MCDA 가중치의 일반성:** 논문 기반 가중치는 범용적이나, 특정 지역/환경에서는 조정이 필요할 수 있음
3. **외부 데이터 의존:** 지질도, 토양도, 유적 데이터는 사용자가 사전에 다운로드하여 준비해야 함
4. **트렌치 배치의 보조적 성격:** 자동 배치는 참고용이며, 최종 배치는 전문가 판단으로 조정 필요
5. **보고서 자동 생성의 한계:** 템플릿 기반이므로, 프로젝트 특수 사항은 수동 편집 필요

---

## 9. 실현 가능성 평가

| 구성요소 | 실현성 | 비고 |
|---------|--------|------|
| DEM 전처리 | 100% | GDAL 표준 기능 |
| 지형 분석 | 100% | QGIS 내장 알고리즘 |
| 수계 분석 | 100% | SAGA 내장 |
| 고지형 복원 (충적층 식별) | 90% | 지질도 기반 |
| 외부 데이터 연계 | 90% | 사전 다운로드 방식 |
| MCDA 점수화 | 100% | 기존 스크립트 검증 완료 |
| 출처 매칭 | 90% | JSON 규칙 기반 |
| 트렌치 배치 | 85% | 격자 + 지형 기반 |
| 보고서 생성 | 90% | Jinja2/PDF |
| 납품 패키지 | 90% | QGIS API |
| **전체** | **약 92%** | — |
