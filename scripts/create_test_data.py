"""테스트용 DEM + 조사구역 생성 스크립트 — QGIS Python Console에서 실행"""
import numpy as np
from osgeo import gdal, ogr, osr

gdal.UseExceptions()
output_dir = "/Users/kwonyoungin/Documents/gis"

# === 1. 샘플 DEM 생성 (EPSG:5186) ===
rows, cols = 500, 500
pixel_size = 5  # 5m 해상도

origin_x = 200000
origin_y = 450000

x = np.linspace(0, 1, cols)
y = np.linspace(0, 1, rows)
xx, yy = np.meshgrid(x, y)

# 기본 경사면 + 구릉 2개 + 계곡
base = 80 - 20 * yy
hill1 = 15 * np.exp(-((xx - 0.3)**2 + (yy - 0.4)**2) / 0.01)
hill2 = 12 * np.exp(-((xx - 0.7)**2 + (yy - 0.3)**2) / 0.015)
valley = -8 * np.exp(-(yy - 0.6)**2 / 0.005)

dem_arr = (base + hill1 + hill2 + valley).astype(np.float32)

driver = gdal.GetDriverByName('GTiff')
dem_path = f"{output_dir}/dem.tif"
ds = driver.Create(dem_path, cols, rows, 1, gdal.GDT_Float32)
ds.SetGeoTransform((origin_x, pixel_size, 0, origin_y, 0, -pixel_size))

srs = osr.SpatialReference()
srs.ImportFromEPSG(5186)
ds.SetProjection(srs.ExportToWkt())

band = ds.GetRasterBand(1)
band.SetNoDataValue(-9999)
band.WriteArray(dem_arr)
ds.FlushCache()
ds = None
print(f"DEM 생성 완료: {dem_path} ({cols}x{rows}, {pixel_size}m)")

# === 2. 조사구역 Shapefile ===
survey_path = f"{output_dir}/survey_area.shp"
drv = ogr.GetDriverByName('ESRI Shapefile')

import os
for ext in ['.shp', '.shx', '.dbf', '.prj', '.cpg']:
    p = survey_path.replace('.shp', ext)
    if os.path.exists(p):
        os.remove(p)

ds = drv.CreateDataSource(survey_path)
layer = ds.CreateLayer('survey', srs=srs, geom_type=ogr.wkbPolygon)
layer.CreateField(ogr.FieldDefn('name', ogr.OFTString))

cx = origin_x + cols * pixel_size / 2
cy = origin_y - rows * pixel_size / 2
half = 400

ring = ogr.Geometry(ogr.wkbLinearRing)
ring.AddPoint(cx - half, cy - half)
ring.AddPoint(cx + half, cy - half)
ring.AddPoint(cx + half, cy + half)
ring.AddPoint(cx - half, cy + half)
ring.AddPoint(cx - half, cy - half)

poly = ogr.Geometry(ogr.wkbPolygon)
poly.AddGeometry(ring)

feat = ogr.Feature(layer.GetLayerDefn())
feat.SetField('name', '테스트 조사구역')
feat.SetGeometry(poly)
layer.CreateFeature(feat)
ds = None
print(f"조사구역 생성 완료: {survey_path} (800m x 800m)")
print("\n테스트 데이터 준비 완료! Processing Toolbox에서 '01. DEM 전처리'를 실행하세요.")
