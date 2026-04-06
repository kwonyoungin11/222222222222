"""전체 파이프라인 테스트 — QGIS Python Console에서 실행"""
import os
import processing

BASE = "/Users/kwonyoungin/Documents/gis"
OUT = os.path.join(BASE, "output")
os.makedirs(OUT, exist_ok=True)

print("=" * 50)
print("고지형분석 파이프라인 테스트 시작")
print("=" * 50)

# 01. DEM 전처리
print("\n[1/8] DEM 전처리...")
r1 = processing.run("paleoarchaeology:dem_preprocessing", {
    'INPUT_DEM': os.path.join(BASE, "dem.tif"),
    'INPUT_SURVEY': os.path.join(BASE, "survey_area.shp"),
    'BUFFER_DISTANCE': 200,
    'OUTPUT_DIR': OUT,
})
print(f"  DEM 클립: {r1.get('OUTPUT_DEM_CLIP', 'N/A')}")

# 02. 지형 분석
print("\n[2/8] 지형 분석...")
r2 = processing.run("paleoarchaeology:terrain_analysis", {
    'INPUT_DEM': os.path.join(OUT, "dem_clip.tif"),
    'TPI_RADIUS': 10,
    'CONTOUR_INTERVAL': 5,
    'OUTPUT_DIR': OUT,
})
print(f"  경사도: {r2.get('OUTPUT_SLOPE', 'N/A')}")
print(f"  TPI: {r2.get('OUTPUT_TPI', 'N/A')}")

# 03. 수계 분석
print("\n[3/8] 수계 분석...")
r3 = processing.run("paleoarchaeology:hydro_analysis", {
    'INPUT_DEM': os.path.join(OUT, "dem_clip.tif"),
    'OUTPUT_DIR': OUT,
})
print(f"  수계 거리: {r3.get('OUTPUT_WATER_DISTANCE', 'N/A')}")

# 06. MCDA 점수화
print("\n[4/8] MCDA 점수화...")
r6 = processing.run("paleoarchaeology:mcda_scoring", {
    'INPUT_SLOPE': os.path.join(OUT, "slope.tif"),
    'INPUT_ASPECT': os.path.join(OUT, "aspect.tif"),
    'INPUT_TPI': os.path.join(OUT, "tpi.tif"),
    'INPUT_DEM': os.path.join(OUT, "dem_clip.tif"),
    'INPUT_WATER_DIST': os.path.join(OUT, "water_distance.tif"),
    'WEIGHTS_FILE': os.path.join(BASE, "paleo_archaeology_plugin/data/weights_prehistoric.json"),
    'OUTPUT_DIR': OUT,
})
print(f"  점수 래스터: {r6.get('OUTPUT_SCORE', 'N/A')}")
print(f"  등급 구역: {r6.get('OUTPUT_ZONES', 'N/A')}")

# 07. 출처 매칭
print("\n[5/8] 출처 매칭...")
r7 = processing.run("paleoarchaeology:citation_matcher", {
    'INPUT_ZONES': os.path.join(OUT, "potential_zones.shp"),
    'INPUT_SLOPE': os.path.join(OUT, "slope.tif"),
    'INPUT_TPI': os.path.join(OUT, "tpi.tif"),
    'INPUT_ASPECT': os.path.join(OUT, "aspect.tif"),
    'INPUT_WATER_DIST': os.path.join(OUT, "water_distance.tif"),
    'INPUT_CITATION_DB': os.path.join(BASE, "paleo_archaeology_plugin/data/citation_db.json"),
    'OUTPUT_DIR': OUT,
})
print(f"  근거 보고서: {r7.get('OUTPUT_EVIDENCE', 'N/A')}")

# 08. 트렌치 배치
print("\n[6/8] 트렌치 배치...")
r8 = processing.run("paleoarchaeology:trench_layout", {
    'INPUT_ZONES': os.path.join(OUT, "potential_zones.shp"),
    'INPUT_TPI': os.path.join(OUT, "tpi.tif"),
    'INPUT_SLOPE': os.path.join(OUT, "slope.tif"),
    'GRADE1_SPACING': 20,
    'GRADE2_SPACING': 40,
    'TRENCH_WIDTH': 5,
    'TRENCH_LENGTH': 20,
    'OUTPUT_DIR': OUT,
})
print(f"  트렌치: {r8.get('OUTPUT_TRENCH', 'N/A')}")

# 09. 보고서 생성
print("\n[7/8] 보고서 생성...")
r9 = processing.run("paleoarchaeology:report_generator", {
    'INPUT_EVIDENCE': os.path.join(OUT, "evidence_report.json"),
    'INPUT_WEIGHTS': os.path.join(BASE, "paleo_archaeology_plugin/data/weights_prehistoric.json"),
    'PROJECT_TITLE': '테스트지구 고지형분석',
    'OUTPUT_DIR': OUT,
})
print(f"  보고서: {r9.get('OUTPUT_REPORT', 'N/A')}")

# 결과 레이어 로드
print("\n[8/8] 레이어 로드...")
from qgis.core import QgsProject, QgsRasterLayer, QgsVectorLayer
project = QgsProject.instance()

layers_to_add = [
    (os.path.join(OUT, "hillshade.tif"), "음영기복", "gdal"),
    (os.path.join(OUT, "archaeological_score.tif"), "유적잠재력 점수", "gdal"),
    (os.path.join(OUT, "contour.shp"), "등고선", "ogr"),
    (os.path.join(OUT, "potential_zones.shp"), "잠재력 등급", "ogr"),
    (os.path.join(OUT, "trench_layout.shp"), "트렌치 배치", "ogr"),
    (os.path.join(BASE, "survey_area.shp"), "조사구역", "ogr"),
]

for path, name, provider in layers_to_add:
    if os.path.exists(path):
        if provider == "gdal":
            lyr = QgsRasterLayer(path, name)
        else:
            lyr = QgsVectorLayer(path, name, provider)
        if lyr.isValid():
            project.addMapLayer(lyr)
            print(f"  + {name}")
        else:
            print(f"  X {name} (invalid)")
    else:
        print(f"  - {name} (파일 없음)")

print("\n" + "=" * 50)
print("파이프라인 완료!")
print(f"결과 폴더: {OUT}")
print("=" * 50)
