"""플러그인 등록 + 전체 파이프라인 실행 — QGIS Python Console에서 실행"""
import os
import traceback

# === 플러그인 강제 등록 ===
from qgis.core import QgsApplication
from paleo_archaeology_plugin.provider import PaleoArchaeologyProvider

existing = [p for p in QgsApplication.processingRegistry().providers() if p.id() == 'paleoarchaeology']
if not existing:
    prov = PaleoArchaeologyProvider()
    QgsApplication.processingRegistry().addProvider(prov)
    print("[OK] 플러그인 등록 완료")
else:
    print("[OK] 플러그인 이미 등록됨")

import processing

BASE = "/Users/kwonyoungin/Documents/gis"
OUT = os.path.join(BASE, "output")
os.makedirs(OUT, exist_ok=True)

print("=" * 50)
print("고지형분석 파이프라인 테스트 시작")
print("=" * 50)

try:
    # 01. DEM 전처리
    print("\n[1/7] DEM 전처리...")
    r1 = processing.run("paleoarchaeology:dem_preprocessing", {
        'INPUT_DEM': os.path.join(BASE, "dem.tif"),
        'INPUT_SURVEY': os.path.join(BASE, "survey_area.shp"),
        'BUFFER_DISTANCE': 200,
        'OUTPUT_DIR': OUT,
    })
    dem_clip = r1['OUTPUT_DEM_CLIP']
    survey_buf = r1['OUTPUT_SURVEY_BUFFERED']
    print(f"  DEM: {dem_clip}")
    print(f"  버퍼: {survey_buf}")

    # 02. 지형 분석
    print("\n[2/7] 지형 분석...")
    r2 = processing.run("paleoarchaeology:terrain_analysis", {
        'INPUT_DEM': dem_clip,
        'TPI_RADIUS': 10,
        'CONTOUR_INTERVAL': 5,
        'OUTPUT_DIR': OUT,
    })
    slope = r2['OUTPUT_SLOPE']
    aspect = r2['OUTPUT_ASPECT']
    tpi = r2['OUTPUT_TPI']
    hillshade = r2['OUTPUT_HILLSHADE']
    contour = r2['OUTPUT_CONTOUR']
    print(f"  경사도: {slope}")
    print(f"  TPI: {tpi}")

    # 03. 수계 분석
    print("\n[3/7] 수계 분석...")
    r3 = processing.run("paleoarchaeology:hydro_analysis", {
        'INPUT_DEM': dem_clip,
        'OUTPUT_DIR': OUT,
    })
    water_dist = r3['OUTPUT_WATER_DISTANCE']
    print(f"  수계 거리: {water_dist}")

    # 06. MCDA 점수화
    print("\n[4/7] MCDA 점수화...")
    r6 = processing.run("paleoarchaeology:mcda_scoring", {
        'INPUT_SLOPE': slope,
        'INPUT_ASPECT': aspect,
        'INPUT_TPI': tpi,
        'INPUT_DEM': dem_clip,
        'INPUT_WATER_DIST': water_dist,
        'WEIGHTS_FILE': os.path.join(BASE, "paleo_archaeology_plugin/data/weights_prehistoric.json"),
        'OUTPUT_DIR': OUT,
    })
    score = r6['OUTPUT_SCORE']
    zones = r6['OUTPUT_ZONES']
    print(f"  점수: {score}")
    print(f"  등급: {zones}")

    # 07. 출처 매칭
    print("\n[5/7] 출처 매칭...")
    r7 = processing.run("paleoarchaeology:citation_matcher", {
        'INPUT_ZONES': zones,
        'INPUT_SLOPE': slope,
        'INPUT_TPI': tpi,
        'INPUT_ASPECT': aspect,
        'INPUT_WATER_DIST': water_dist,
        'INPUT_CITATION_DB': os.path.join(BASE, "paleo_archaeology_plugin/data/citation_db.json"),
        'OUTPUT_DIR': OUT,
    })
    evidence = r7['OUTPUT_EVIDENCE']
    print(f"  근거: {evidence}")

    # 08. 트렌치 배치
    print("\n[6/7] 트렌치 배치...")
    r8 = processing.run("paleoarchaeology:trench_layout", {
        'INPUT_ZONES': zones,
        'INPUT_TPI': tpi,
        'INPUT_SLOPE': slope,
        'GRADE1_SPACING': 20,
        'GRADE2_SPACING': 40,
        'TRENCH_WIDTH': 5,
        'TRENCH_LENGTH': 20,
        'OUTPUT_DIR': OUT,
    })
    trench = r8['OUTPUT_TRENCH']
    print(f"  트렌치: {trench}")

    # 09. 보고서 생성
    print("\n[7/7] 보고서 생성...")
    r9 = processing.run("paleoarchaeology:report_generator", {
        'INPUT_EVIDENCE': evidence,
        'INPUT_WEIGHTS': os.path.join(BASE, "paleo_archaeology_plugin/data/weights_prehistoric.json"),
        'PROJECT_TITLE': '테스트지구 고지형분석',
        'OUTPUT_DIR': OUT,
    })
    report = r9['OUTPUT_REPORT']
    print(f"  보고서: {report}")

    # 레이어 로드
    print("\n레이어 로드 중...")
    from qgis.core import QgsProject, QgsRasterLayer, QgsVectorLayer
    project = QgsProject.instance()

    raster_layers = [
        (str(hillshade), "음영기복"),
        (str(score), "유적잠재력 점수"),
    ]
    vector_layers = [
        (str(contour), "등고선"),
        (str(zones), "잠재력 등급"),
        (str(trench), "트렌치 배치"),
        (os.path.join(BASE, "survey_area.shp"), "조사구역"),
    ]

    for path, name in raster_layers:
        if os.path.exists(path):
            lyr = QgsRasterLayer(path, name)
            if lyr.isValid():
                project.addMapLayer(lyr)
                print(f"  + {name}")

    for path, name in vector_layers:
        if os.path.exists(path):
            lyr = QgsVectorLayer(path, name, "ogr")
            if lyr.isValid():
                project.addMapLayer(lyr)
                print(f"  + {name}")

    print("\n" + "=" * 50)
    print("파이프라인 완료!")
    files = [f for f in os.listdir(OUT) if not f.startswith('.') and not f.startswith('_')]
    print(f"출력 파일 ({len(files)}개): {sorted(files)}")
    print("=" * 50)

except Exception as e:
    print(f"\n!!! 에러: {e}")
    traceback.print_exc()
