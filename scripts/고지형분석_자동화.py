# ================================================================
# 고지형분석 자동화 스크립트
# Archaeological Paleotopographic Analysis — Automated Pipeline
# ================================================================
# 사용법: QGIS > Plugins > Python Console > Editor 탭에 붙여넣기 > 실행(▶)
# 작성: 2026-04-06
#
# 논문 근거:
#   - 경사도 가중치: Vogel et al. (2016) doi:10.1002/gea.21560
#   - TPI 방법론: Schneider et al. (2017) doi:10.1002/arp.1571
#   - 사면향·수계: Legg & Anderton (2010) doi:10.1002/gea.20335
#   - 통합 모델: Zwertvaegher et al. (2010) doi:10.1002/gea.20332
#   - 한국 사례: Jon et al. (2023) doi:10.1111/arcm.12912
# ================================================================

import os
import sys
import numpy as np
import processing

from osgeo import gdal, ogr, osr
from qgis.core import (
    QgsProject, QgsRasterLayer, QgsVectorLayer,
    QgsCoordinateReferenceSystem, QgsCoordinateTransform,
    QgsPrintLayout, QgsLayoutItemMap, QgsLayoutItemLabel,
    QgsLayoutItemLegend, QgsLayoutItemScaleBar, QgsLayoutItemPicture,
    QgsLayoutSize, QgsLayoutPoint, QgsLayoutMeasurement,
    QgsUnitTypes, QgsLayoutExporter,
    QgsRasterBandStats, QgsSingleBandPseudoColorRenderer,
    QgsColorRampShader, QgsRasterShader,
    QgsFillSymbol, QgsSimpleFillSymbolLayer,
    QgsVectorFileWriter, QgsFields, QgsField, QgsFeature, QgsGeometry
)
from qgis.utils import iface
from PyQt5.QtGui import QColor, QFont
from PyQt5.QtCore import QRectF, QSizeF, QVariant, Qt
from PyQt5.QtXml import QDomDocument

gdal.UseExceptions()

# ================================================================
# ★ 여기만 수정하세요
# ================================================================
DEM_PATH      = r"/Users/kwonyoungin/Documents/gis/dem.tif"        # DEM 파일 경로
SURVEY_PATH   = r"/Users/kwonyoungin/Documents/gis/survey_area.shp" # 조사구역 경계
OUTPUT_DIR    = r"/Users/kwonyoungin/Documents/gis/output"          # 결과 폴더
BUFFER_M      = 500        # 분석 버퍼 (미터) — 조사구역 바깥 확장 범위
CONTOUR_M     = 5          # 등고선 간격 (미터)
TPI_RADIUS    = 25         # TPI 반경 (셀 수) — 25셀 권장 (Schneider 2017)
PROJECT_TITLE = "○○지구 고지형분석도"   # 도면 제목
SURVEYOR      = "작성자: "             # 작성자

# 가중치 (논문 기반 — 합계 반드시 1.0)
WEIGHTS = {
    'slope':      0.30,   # 경사도 — Vogel et al. (2016)
    'tpi':        0.25,   # TPI    — Schneider et al. (2017)
    'aspect':     0.20,   # 사면향  — Legg & Anderton (2010)
    'water_dist': 0.15,   # 수계거리 — Gyucha et al. (2011)
    'elevation':  0.10,   # 상대표고 — 기본변수
}
# ================================================================

os.makedirs(OUTPUT_DIR, exist_ok=True)
log = []

def msg(text):
    print(text)
    log.append(text)

msg("=" * 60)
msg("고지형분석 자동화 시작")
msg("=" * 60)


# ────────────────────────────────────────────────────────
# 1단계: DEM 클립 (조사구역 + 버퍼)
# ────────────────────────────────────────────────────────
msg("\n[1/6] DEM 클립 중...")

buf_shp = os.path.join(OUTPUT_DIR, "survey_buffer.shp")
clipped_dem = os.path.join(OUTPUT_DIR, "dem_clipped.tif")

# 버퍼 생성
processing.run("native:buffer", {
    'INPUT': SURVEY_PATH,
    'DISTANCE': BUFFER_M,
    'SEGMENTS': 5,
    'END_CAP_STYLE': 0,
    'JOIN_STYLE': 0,
    'MITER_LIMIT': 2,
    'DISSOLVE': True,
    'OUTPUT': buf_shp
})

# DEM 클립
processing.run("gdal:cliprasterbymasklayer", {
    'INPUT': DEM_PATH,
    'MASK': buf_shp,
    'NODATA': -9999,
    'CROP_TO_CUTLINE': True,
    'KEEP_RESOLUTION': True,
    'OUTPUT': clipped_dem
})
msg(f"  ✓ DEM 클립 완료: {clipped_dem}")


# ────────────────────────────────────────────────────────
# 2단계: 기본 지형 분석
# ────────────────────────────────────────────────────────
msg("\n[2/6] 지형 분석 실행 중...")

hillshade_path = os.path.join(OUTPUT_DIR, "hillshade.tif")
slope_path     = os.path.join(OUTPUT_DIR, "slope.tif")
aspect_path    = os.path.join(OUTPUT_DIR, "aspect.tif")
contour_path   = os.path.join(OUTPUT_DIR, "contour.shp")
tpi_path       = os.path.join(OUTPUT_DIR, "tpi.tif")
streams_path   = os.path.join(OUTPUT_DIR, "streams.shp")
stream_dist_path = os.path.join(OUTPUT_DIR, "stream_distance.tif")

# 음영기복 (Hillshade)
processing.run("gdal:hillshade", {
    'INPUT': clipped_dem, 'BAND': 1,
    'Z_FACTOR': 1.5, 'SCALE': 1,
    'AZIMUTH': 315, 'ALTITUDE': 45,
    'COMBINED': False, 'MULTIDIRECTIONAL': False,
    'OUTPUT': hillshade_path
})
msg("  ✓ 음영기복 완료")

# 경사도 (Slope) — 단위: degree
processing.run("gdal:slope", {
    'INPUT': clipped_dem, 'BAND': 1,
    'AS_PERCENT': False, 'SCALE': 1,
    'OUTPUT': slope_path
})
msg("  ✓ 경사도 완료")

# 사면향 (Aspect) — 0-360°
processing.run("gdal:aspect", {
    'INPUT': clipped_dem, 'BAND': 1,
    'TRIG_ANGLE': False, 'ZERO_FLAT': False,
    'COMPUTE_EDGES': True, 'ZEVENBERGEN': False,
    'OUTPUT': aspect_path
})
msg("  ✓ 사면향 완료")

# 등고선 (Contour)
processing.run("gdal:contour", {
    'INPUT': clipped_dem, 'BAND': 1,
    'INTERVAL': CONTOUR_M,
    'FIELD_NAME': 'ELEV',
    'OUTPUT': contour_path
})
msg(f"  ✓ 등고선 완료 ({CONTOUR_M}m 간격)")

# TPI 계산 (numpy GDAL 직접 — focal mean 방식)
msg("  TPI 계산 중 (반경 {}셀)...".format(TPI_RADIUS))
dem_ds = gdal.Open(clipped_dem)
dem_band = dem_ds.GetRasterBand(1)
dem_arr = dem_band.ReadAsArray().astype(float)
nodata_val = dem_band.GetNoDataValue() or -9999
dem_arr[dem_arr == nodata_val] = np.nan

# Focal mean (sliding window average)
r = TPI_RADIUS
rows, cols = dem_arr.shape
tpi_arr = np.full_like(dem_arr, np.nan)

# 패딩 후 평균 계산
dem_padded = np.pad(dem_arr, r, mode='edge')
for i in range(rows):
    for j in range(cols):
        window = dem_padded[i:i+2*r+1, j:j+2*r+1]
        focal_mean = np.nanmean(window)
        tpi_arr[i, j] = dem_arr[i, j] - focal_mean

# TPI를 표준편차 단위로 정규화
tpi_std = np.nanstd(tpi_arr)
if tpi_std > 0:
    tpi_norm = tpi_arr / tpi_std
else:
    tpi_norm = tpi_arr

# TPI 래스터 저장
driver = gdal.GetDriverByName("GTiff")
tpi_ds = driver.Create(tpi_path, cols, rows, 1, gdal.GDT_Float32)
tpi_ds.SetGeoTransform(dem_ds.GetGeoTransform())
tpi_ds.SetProjection(dem_ds.GetProjection())
tpi_band = tpi_ds.GetRasterBand(1)
tpi_band.SetNoDataValue(-9999)
tpi_out = np.where(np.isnan(tpi_norm), -9999, tpi_norm)
tpi_band.WriteArray(tpi_out.astype(np.float32))
tpi_ds.FlushCache()
tpi_ds = None
msg("  ✓ TPI 완료")

# 수계 추출 (Flow Accumulation → 임계값)
try:
    flow_acc_path = os.path.join(OUTPUT_DIR, "flow_acc.tif")
    processing.run("saga:flowaccumulationtopdown", {
        'ELEVATION': clipped_dem,
        'FLOW': flow_acc_path,
        'METHOD': 0
    })
    # 임계값으로 스트림 추출 (상위 5% 유량)
    acc_ds = gdal.Open(flow_acc_path)
    acc_arr = acc_ds.GetRasterBand(1).ReadAsArray().astype(float)
    threshold = np.nanpercentile(acc_arr[acc_arr > 0], 95)
    stream_arr = (acc_arr >= threshold).astype(np.uint8)

    # 스트림 래스터 → 거리 래스터
    stream_rast = os.path.join(OUTPUT_DIR, "stream_rast.tif")
    st_ds = driver.Create(stream_rast, cols, rows, 1, gdal.GDT_Byte)
    st_ds.SetGeoTransform(dem_ds.GetGeoTransform())
    st_ds.SetProjection(dem_ds.GetProjection())
    st_ds.GetRasterBand(1).WriteArray(stream_arr)
    st_ds.FlushCache()
    st_ds = None

    # 수계까지 거리 (미터)
    processing.run("gdal:proximity", {
        'INPUT': stream_rast,
        'BAND': 1,
        'VALUES': '1',
        'UNITS': 0,   # 픽셀 단위
        'OUTPUT': stream_dist_path
    })
    # 픽셀 → 미터 변환
    pixel_size = abs(dem_ds.GetGeoTransform()[1])
    dist_ds = gdal.Open(stream_dist_path, gdal.GA_Update)
    dist_arr = dist_ds.GetRasterBand(1).ReadAsArray().astype(float)
    dist_arr = dist_arr * pixel_size
    dist_ds.GetRasterBand(1).WriteArray(dist_arr.astype(np.float32))
    dist_ds.FlushCache()
    dist_ds = None
    msg("  ✓ 수계 및 수계거리 완료")
    HAS_WATER = True
except Exception as e:
    msg(f"  ⚠ 수계 분석 실패 ({e}) — 수계거리 가중치를 표고에 합산합니다")
    HAS_WATER = False

dem_ds = None


# ────────────────────────────────────────────────────────
# 3단계: 유적형성 가능성 점수 계산 (논문 기반 MCDA)
# ────────────────────────────────────────────────────────
msg("\n[3/6] 유적형성 가능성 점수 계산 중...")
msg("  가중치: " + " / ".join([f"{k}={v}" for k, v in WEIGHTS.items()]))

def load_arr(path):
    ds = gdal.Open(path)
    arr = ds.GetRasterBand(1).ReadAsArray().astype(float)
    nd = ds.GetRasterBand(1).GetNoDataValue()
    if nd is not None:
        arr[arr == nd] = np.nan
    ds = None
    return arr

slope_arr  = load_arr(slope_path)
aspect_arr = load_arr(aspect_path)
dem_arr2   = load_arr(clipped_dem)

# ── 경사도 점수 (Vogel et al. 2016) ──
def score_slope(s):
    score = np.where(s <= 3,  100,
            np.where(s <= 8,   85,
            np.where(s <= 15,  65,
            np.where(s <= 25,  35, 10))))
    return score.astype(float)

s_slope = score_slope(slope_arr)
s_slope = np.where(np.isnan(slope_arr), np.nan, s_slope)

# ── TPI 점수 (Schneider et al. 2017) — 표준편차 기준 ──
tpi_arr2 = load_arr(tpi_path)
def score_tpi(t):
    score = np.where(t > 0.5,   90,   # 돌출지형 — 방어·조망 우세
            np.where(t > 0.0,   80,   # 약간 돌출 — 평탄 고지
            np.where(t > -0.5,  50,   # 평탄 또는 약간 함몰
                                20))  # 저지대·계곡
    return score.astype(float)

s_tpi = score_tpi(tpi_arr2)
s_tpi = np.where(np.isnan(tpi_arr2), np.nan, s_tpi)

# ── 사면향 점수 (Legg & Anderton 2010) ──
def score_aspect(a):
    score = np.where(a < 0, 70,       # 평탄지 (-1로 표시)
            np.where((a >= 135) & (a <= 225), 100,   # 남향
            np.where(((a >= 90) & (a < 135)) | ((a > 225) & (a <= 270)), 80,  # 동남·서남
            np.where(((a >= 45) & (a < 90))  | ((a > 270) & (a <= 315)), 55,  # 동·서
                     30))))   # 북향
    return score.astype(float)

s_aspect = score_aspect(aspect_arr)
s_aspect = np.where(np.isnan(aspect_arr), np.nan, s_aspect)

# ── 표고 상대순위 점수 ──
dem_valid = dem_arr2[~np.isnan(dem_arr2)]
p20 = np.percentile(dem_valid, 20)
p40 = np.percentile(dem_valid, 40)
p80 = np.percentile(dem_valid, 80)

def score_elevation(e):
    score = np.where((e >= p40) & (e <= p80), 100,
            np.where((e >= p20) & (e < p40),   70,
            np.where(e > p80,                  70,
                                               30)))
    return score.astype(float)

s_elev = score_elevation(dem_arr2)
s_elev = np.where(np.isnan(dem_arr2), np.nan, s_elev)

# ── 수계거리 점수 (Gyucha et al. 2011) ──
if HAS_WATER:
    dist_arr2 = load_arr(stream_dist_path)
    def score_water(d):
        score = np.where((d >= 50) & (d <= 300),  100,
                np.where((d > 300) & (d <= 600),    80,
                np.where(d < 50,                    40,
                np.where((d > 600) & (d <= 1500),   55,
                                                    25))))
        return score.astype(float)
    s_water = score_water(dist_arr2)
    s_water = np.where(np.isnan(dist_arr2), np.nan, s_water)
    w_water = WEIGHTS['water_dist']
    w_elev  = WEIGHTS['elevation']
else:
    s_water = s_elev.copy()
    w_water = 0.0
    w_elev  = WEIGHTS['elevation'] + WEIGHTS['water_dist']

# ── 복합 점수 합산 ──
composite = (
    WEIGHTS['slope']  * s_slope  +
    WEIGHTS['tpi']    * s_tpi    +
    WEIGHTS['aspect'] * s_aspect +
    w_water           * s_water  +
    w_elev            * s_elev
)

# 마스크 처리
mask = np.isnan(s_slope) | np.isnan(s_tpi) | np.isnan(s_aspect) | np.isnan(s_elev)
composite[mask] = np.nan

# 점수 래스터 저장
score_path = os.path.join(OUTPUT_DIR, "potential_score.tif")
dem_ds_ref = gdal.Open(clipped_dem)
geo = dem_ds_ref.GetGeoTransform()
proj = dem_ds_ref.GetProjection()
rows2, cols2 = composite.shape
score_ds = driver.Create(score_path, cols2, rows2, 1, gdal.GDT_Float32)
score_ds.SetGeoTransform(geo)
score_ds.SetProjection(proj)
score_band = score_ds.GetRasterBand(1)
score_band.SetNoDataValue(-9999)
score_band.WriteArray(np.where(np.isnan(composite), -9999, composite).astype(np.float32))
score_ds.FlushCache()
score_ds = None
dem_ds_ref = None
msg("  ✓ 복합 점수 래스터 저장 완료")

# ── 분류 래스터 (고/중/저/매우낮음) ──
class_path = os.path.join(OUTPUT_DIR, "potential_class.tif")
class_arr = np.where(composite >= 75, 4,    # 고잠재력
            np.where(composite >= 55, 3,    # 중잠재력
            np.where(composite >= 35, 2,    # 저잠재력
            np.where(~np.isnan(composite),1,  # 매우낮음
                     0))))                  # NoData

dem_ds_ref2 = gdal.Open(clipped_dem)
cls_ds = driver.Create(class_path, cols2, rows2, 1, gdal.GDT_Byte)
cls_ds.SetGeoTransform(dem_ds_ref2.GetGeoTransform())
cls_ds.SetProjection(dem_ds_ref2.GetProjection())
cls_ds.GetRasterBand(1).SetNoDataValue(0)
cls_ds.GetRasterBand(1).WriteArray(class_arr.astype(np.uint8))
cls_ds.FlushCache()
cls_ds = None
dem_ds_ref2 = None

# 통계 출력
valid_mask = ~np.isnan(composite)
msg(f"\n  ─ 잠재력 분포 통계 ─")
msg(f"  고잠재력  (75-100점): {np.sum(composite[valid_mask] >= 75):,} 셀")
msg(f"  중잠재력  (55- 75점): {np.sum((composite[valid_mask] >= 55) & (composite[valid_mask] < 75)):,} 셀")
msg(f"  저잠재력  (35- 55점): {np.sum((composite[valid_mask] >= 35) & (composite[valid_mask] < 55)):,} 셀")
msg(f"  매우낮음  ( 0- 35점): {np.sum(composite[valid_mask] < 35):,} 셀")


# ────────────────────────────────────────────────────────
# 4단계: 잠재력 구역 폴리곤 생성
# ────────────────────────────────────────────────────────
msg("\n[4/6] 잠재력 구역 폴리곤 변환 중...")

high_poly_path = os.path.join(OUTPUT_DIR, "high_potential_zones.shp")
all_poly_path  = os.path.join(OUTPUT_DIR, "potential_zones.shp")

# 고잠재력 구역만 폴리곤화
high_arr = np.where(composite >= 75, 1, 0).astype(np.uint8)
high_arr[np.isnan(composite)] = 0

dem_ref3 = gdal.Open(clipped_dem)
high_rast_path = os.path.join(OUTPUT_DIR, "_temp_high.tif")
h_ds = driver.Create(high_rast_path, cols2, rows2, 1, gdal.GDT_Byte)
h_ds.SetGeoTransform(dem_ref3.GetGeoTransform())
h_ds.SetProjection(dem_ref3.GetProjection())
h_ds.GetRasterBand(1).WriteArray(high_arr)
h_ds.FlushCache()
h_ds = None
dem_ref3 = None

# 폴리곤 변환
src_ds = gdal.Open(high_rast_path)
srs = osr.SpatialReference()
srs.ImportFromWkt(src_ds.GetProjection())

drv = ogr.GetDriverByName("ESRI Shapefile")
if os.path.exists(high_poly_path):
    drv.DeleteDataSource(high_poly_path)
dst_ds = drv.CreateDataSource(high_poly_path)
dst_layer = dst_ds.CreateLayer("high_potential", srs=srs)
fd = ogr.FieldDefn("class", ogr.OFTInteger)
dst_layer.CreateField(fd)
fd2 = ogr.FieldDefn("label", ogr.OFTString)
fd2.SetWidth(20)
dst_layer.CreateField(fd2)

gdal.Polygonize(src_ds.GetRasterBand(1), None, dst_layer, 0, [], callback=None)
# 고잠재력(값=1)만 유지
dst_layer.SetAttributeFilter("class = 1")
for feat in dst_layer:
    geom = feat.GetGeometryRef()
    if geom and geom.GetArea() > 0:
        feat.SetField("label", "고잠재력")
        dst_layer.SetFeature(feat)
dst_layer.SetAttributeFilter(None)
dst_ds.Destroy()
src_ds = None
msg("  ✓ 고잠재력 구역 폴리곤 생성 완료")

# 전체 분류 폴리곤
processing.run("gdal:polygonize", {
    'INPUT': class_path,
    'BAND': 1,
    'FIELD': 'class',
    'OUTPUT': all_poly_path
})
msg("  ✓ 전체 잠재력 구역 폴리곤 생성 완료")


# ────────────────────────────────────────────────────────
# 5단계: QGIS 레이어 로드 및 스타일 적용
# ────────────────────────────────────────────────────────
msg("\n[5/6] 레이어 로드 및 스타일 적용 중...")

project = QgsProject.instance()

def add_raster(path, name, visible=True):
    lyr = QgsRasterLayer(path, name)
    if not lyr.isValid():
        msg(f"  ⚠ 레이어 로드 실패: {name}")
        return None
    project.addMapLayer(lyr)
    if iface.layerTreeView():
        node = project.layerTreeRoot().findLayer(lyr.id())
        if node:
            node.setItemVisibilityChecked(visible)
    return lyr

def add_vector(path, name, visible=True):
    lyr = QgsVectorLayer(path, name, "ogr")
    if not lyr.isValid():
        msg(f"  ⚠ 레이어 로드 실패: {name}")
        return None
    project.addMapLayer(lyr)
    if iface.layerTreeView():
        node = project.layerTreeRoot().findLayer(lyr.id())
        if node:
            node.setItemVisibilityChecked(visible)
    return lyr

# 레이어 추가
hs_lyr    = add_raster(hillshade_path,  "음영기복")
score_lyr = add_raster(score_path,      "유적잠재력 점수")
ct_lyr    = add_vector(contour_path,    f"등고선 ({CONTOUR_M}m)")
hp_lyr    = add_vector(high_poly_path,  "★ 고잠재력 구역", visible=True)
ap_lyr    = add_vector(all_poly_path,   "잠재력 전체 분류", visible=False)
sv_lyr    = add_vector(SURVEY_PATH,     "지표조사 구역")

# 음영기복 스타일 (회색 반투명)
if hs_lyr:
    hs_lyr.renderer().setOpacity(0.7)

# 잠재력 점수 스타일 (연속 색상)
if score_lyr:
    provider = score_lyr.dataProvider()
    stats = provider.bandStatistics(1, QgsRasterBandStats.All)
    shader = QgsRasterShader()
    color_ramp = QgsColorRampShader()
    color_ramp.setColorRampType(QgsColorRampShader.Interpolated)
    color_ramp.setColorRampItemList([
        QgsColorRampShader.ColorRampItem(0,   QColor(200, 200, 200, 100), "0 — 잠재력 낮음"),
        QgsColorRampShader.ColorRampItem(35,  QColor(173, 216, 230, 150), "35"),
        QgsColorRampShader.ColorRampItem(55,  QColor(255, 255, 0,   160), "55 — 중"),
        QgsColorRampShader.ColorRampItem(75,  QColor(255, 140, 0,   180), "75"),
        QgsColorRampShader.ColorRampItem(100, QColor(220, 30,  30,  200), "100 — 고잠재력"),
    ])
    shader.setRasterShaderFunction(color_ramp)
    renderer = QgsSingleBandPseudoColorRenderer(provider, 1, shader)
    renderer.setOpacity(0.55)
    score_lyr.setRenderer(renderer)

# 고잠재력 구역 스타일 (빨간 반투명 + 굵은 테두리)
if hp_lyr:
    sym = QgsFillSymbol.createSimple({
        'color': '220,30,30,120',
        'outline_color': '180,0,0,255',
        'outline_width': '0.8',
        'outline_style': 'solid',
        'style': 'solid'
    })
    hp_lyr.renderer().setSymbol(sym)

# 등고선 스타일 (얇은 회색)
if ct_lyr:
    ct_lyr.renderer().symbol().setColor(QColor(80, 80, 80))
    ct_lyr.renderer().symbol().setWidth(0.2)

# 조사구역 스타일 (파란 테두리, 투명)
if sv_lyr:
    sym2 = QgsFillSymbol.createSimple({
        'color': '0,0,0,0',
        'outline_color': '0,80,200,255',
        'outline_width': '1.2',
        'outline_style': 'dash'
    })
    sv_lyr.renderer().setSymbol(sym2)

iface.mapCanvas().refresh()
msg("  ✓ 스타일 적용 완료")


# ────────────────────────────────────────────────────────
# 6단계: A4 도면 레이아웃 생성 및 PDF 출력
# ────────────────────────────────────────────────────────
msg("\n[6/6] A4 도면 레이아웃 생성 중...")

pdf_path = os.path.join(OUTPUT_DIR, f"고지형분석_{PROJECT_TITLE.replace(' ', '_')}.pdf")

manager = project.layoutManager()
# 기존 같은 이름 레이아웃 삭제
existing = manager.layoutByName("고지형분석도면")
if existing:
    manager.removeLayout(existing)

layout = QgsPrintLayout(project)
layout.initializeDefaults()
layout.setName("고지형분석도면")
layout.setUnits(QgsUnitTypes.LayoutMillimeters)

# A4 세로 (210 × 297mm)
page = layout.pageCollection().pages()[0]
page.setPageSize(QgsLayoutSize(210, 297, QgsUnitTypes.LayoutMillimeters))

# ── 지도 프레임 (10, 30 ~ 200, 220) ──
map_item = QgsLayoutItemMap(layout)
map_item.setRect(QRectF(0, 0, 190, 190))
layout.addLayoutItem(map_item)
map_item.attemptSetSceneRect(QRectF(10, 28, 190, 195))

# 캔버스 범위에 맞추기
canvas_extent = iface.mapCanvas().extent()
map_item.setExtent(canvas_extent)
map_item.setFrameEnabled(True)
map_item.setFrameStrokeWidth(QgsLayoutMeasurement(0.5, QgsUnitTypes.LayoutMillimeters))

# ── 제목 ──
title = QgsLayoutItemLabel(layout)
layout.addLayoutItem(title)
title.setText(PROJECT_TITLE)
title.setFont(QFont("맑은 고딕", 14, QFont.Bold))
title.attemptSetSceneRect(QRectF(10, 5, 190, 12))
title.setHAlign(Qt.AlignHCenter)

# ── 부제목 (방법론 근거) ──
subtitle = QgsLayoutItemLabel(layout)
layout.addLayoutItem(subtitle)
subtitle.setText(
    "고지형분석(MCDA) | 근거: Vogel et al.(2016)·Schneider et al.(2017)·Zwertvaegher et al.(2010) | "
    + SURVEYOR
)
subtitle.setFont(QFont("맑은 고딕", 6))
subtitle.attemptSetSceneRect(QRectF(10, 17, 190, 6))
subtitle.setHAlign(Qt.AlignHCenter)

# ── 범례 ──
legend = QgsLayoutItemLegend(layout)
legend.setTitle("범례")
layout.addLayoutItem(legend)
legend.attemptSetSceneRect(QRectF(145, 230, 60, 55))
legend.setFrameEnabled(True)
legend.setAutoUpdateModel(True)
legend.setStyleFont(QgsLegendStyle.Title, QFont("맑은 고딕", 8, QFont.Bold))
legend.setStyleFont(QgsLegendStyle.SymbolLabel, QFont("맑은 고딕", 7))

# ── 축척 바 ──
scalebar = QgsLayoutItemScaleBar(layout)
layout.addLayoutItem(scalebar)
scalebar.setLinkedMap(map_item)
scalebar.attemptSetSceneRect(QRectF(10, 232, 80, 12))
scalebar.setStyle("Single Box")
scalebar.setUnits(QgsUnitTypes.DistanceMeters)
scalebar.setUnitsPerSegment(500)
scalebar.setNumberOfSegments(4)
scalebar.setFont(QFont("맑은 고딕", 7))

# ── 방위표 ──
arrow = QgsLayoutItemPicture(layout)
layout.addLayoutItem(arrow)
arrow.setPicturePath(":/images/north_arrows/layout_default_north_arrow.svg")
arrow.attemptSetSceneRect(QRectF(10, 226, 15, 15))

# ── 출처·좌표계 ──
source_label = QgsLayoutItemLabel(layout)
layout.addLayoutItem(source_label)
crs_str = project.crs().authid() if project.crs().isValid() else "EPSG:5186"
source_label.setText(
    f"좌표계: {crs_str} | DEM: 국토지리정보원 | 분석도구: QGIS 3.x / GDAL\n"
    f"분석일: 2026-04-06 | 분석방법: 다기준의사결정(MCDA) — 논문 기반 가중치"
)
source_label.setFont(QFont("맑은 고딕", 6))
source_label.attemptSetSceneRect(QRectF(10, 285, 190, 8))

manager.addLayout(layout)
msg("  ✓ 레이아웃 생성 완료")

# ── PDF 출력 ──
exporter = QgsLayoutExporter(layout)
export_settings = QgsLayoutExporter.PdfExportSettings()
export_settings.dpi = 300

result = exporter.exportToPdf(pdf_path, export_settings)
if result == QgsLayoutExporter.Success:
    msg(f"\n{'='*60}")
    msg(f"✅ PDF 출력 완료: {pdf_path}")
    msg(f"{'='*60}")
else:
    msg(f"\n⚠ PDF 출력 오류 (코드: {result}). 레이아웃 창에서 수동 출력 가능.")
    msg("  Project → Layouts → 고지형분석도면 → Export as PDF")

# ── 로그 저장 ──
log_path = os.path.join(OUTPUT_DIR, "분석_로그.txt")
with open(log_path, 'w', encoding='utf-8') as f:
    f.write("\n".join(log))

msg(f"\n📄 로그 저장: {log_path}")
msg("\n결과 파일 목록:")
for fname in sorted(os.listdir(OUTPUT_DIR)):
    if not fname.startswith("_"):
        fpath = os.path.join(OUTPUT_DIR, fname)
        size_kb = os.path.getsize(fpath) / 1024
        msg(f"  {fname:40s} ({size_kb:.0f} KB)")
