# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 프로젝트 개요

문화재 지표조사용 고지형분석 QGIS Processing Provider 플러그인. DEM 입력 → 지형/수계 분석 → MCDA 점수화 → 출처 매칭 → 트렌치 배치 → 보고서/납품 패키지 생성까지 10단계 자동화 파이프라인. 대상 시대는 선사시대(구석기~청동기).

## 테스트

```bash
# 전체 테스트 실행
python -m pytest paleo_archaeology_plugin/tests/ -v

# 단일 테스트 파일
python -m pytest paleo_archaeology_plugin/tests/test_scoring.py -v

# 단일 테스트
python -m pytest paleo_archaeology_plugin/tests/test_scoring.py::TestScoreSlope::test_flat_terrain_scores_100 -v
```

pytest 설정 파일 없음. 표준 pytest discovery 사용.

## 아키텍처

**2계층 구조:** QGIS Processing Algorithm 래퍼(`algorithms/`) + 순수 로직 함수(`core/`)

- `algorithms/` — QGIS Processing API에 의존하는 QgsProcessingAlgorithm 구현체. 각 알고리즘은 독립 실행 가능하며 QGIS Processing Modeler에서 파이프라인 연결 가능. 번호 순서(01~10)로 실행.
- `core/` — **QGIS 의존성 없는** 순수 함수 모듈 (numpy만 사용). 단위 테스트의 주요 대상.
  - `scoring.py`: MCDA 변수별 점수화 + 가중 합산
  - `citations.py`: citation_db.json 규칙 기반 논문-조건 매칭
  - `trench.py`: 격자 트렌치 배치 + 핵심지점(TPI peak, slope break) 추출
- `data/` — JSON 데이터: `weights_prehistoric.json`(MCDA 가중치), `citation_db.json`(논문-조건 태깅 DB)
- `provider.py` — Processing Provider 등록. 새 알고리즘 추가 시 여기에 import + `loadAlgorithms()`에 등록 필요.

**핵심 패턴:** 알고리즘은 `core/` 순수 함수를 호출하여 계산하고, QGIS API는 I/O(래스터 읽기/쓰기, 레이어 관리)에만 사용. 새 로직 추가 시 이 분리를 유지할 것.

## 좌표계/데이터 규약

- 표준 좌표계: **EPSG:5186** (Korean 2000 / Central Belt 2010)
- DEM 입력: GeoTIFF, 1m 또는 5m 해상도
- 조사구역 입력: Shapefile, 폴리곤
- QGIS 내장 GIS 엔진: GDAL, SAGA, GRASS 사용

## 설계 문서

- 설계서: `docs/superpowers/specs/2026-04-06-paleo-archaeology-qgis-plugin-design.md`
- 구현 계획: `docs/superpowers/plans/2026-04-06-paleo-archaeology-plugin.md`
- 기존 검증 스크립트: `scripts/고지형분석_자동화.py` (MCDA 점수화, TPI 계산 등 참조)

## 논문 출처 체계

모든 분석 근거는 DOI 검증된 논문으로 뒷받침. 점수화 함수 docstring에 출처 논문과 DOI가 명시되어 있음. 새 가중치/조건 추가 시 반드시 논문 출처를 포함할 것. 논문 목록: `고지형분석_논문목록.md`
