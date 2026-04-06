from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from osgeo import gdal, ogr
from qgis.core import (
    QgsProcessing,
    QgsProcessingAlgorithm,
    QgsProcessingException,
    QgsProcessingOutputFile,
    QgsProcessingParameterFile,
    QgsProcessingParameterFolderDestination,
    QgsProcessingParameterRasterLayer,
    QgsProcessingParameterVectorLayer,
)

from ..core.citations import match_citations

gdal.UseExceptions()


def _zonal_mean(dataset, geometry) -> float | None:
    """Return a simple bbox-based mean for the raster cells under a polygon envelope."""
    if dataset is None or geometry is None or geometry.IsEmpty():
        return None

    band = dataset.GetRasterBand(1)
    if band is None:
        return None

    geo_transform = dataset.GetGeoTransform()
    if geo_transform[1] == 0 or geo_transform[5] == 0:
        return None

    envelope = geometry.GetEnvelope()

    col_start = max(0, int((envelope[0] - geo_transform[0]) / geo_transform[1]))
    col_end = min(dataset.RasterXSize, int((envelope[1] - geo_transform[0]) / geo_transform[1]) + 1)
    row_start = max(0, int((geo_transform[3] - envelope[3]) / abs(geo_transform[5])))
    row_end = min(dataset.RasterYSize, int((geo_transform[3] - envelope[2]) / abs(geo_transform[5])) + 1)

    if col_end <= col_start or row_end <= row_start:
        return None

    array = band.ReadAsArray(col_start, row_start, col_end - col_start, row_end - row_start)
    if array is None:
        return None

    values = array.astype(np.float64, copy=False)
    valid_mask = np.isfinite(values)

    nodata_value = band.GetNoDataValue()
    if nodata_value is not None:
        if np.isnan(nodata_value):
            valid_mask &= ~np.isnan(values)
        else:
            valid_mask &= values != nodata_value

    if not np.any(valid_mask):
        return None

    return float(np.mean(values[valid_mask]))


def _coerce_grade(value) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


class CitationMatcherAlgorithm(QgsProcessingAlgorithm):
    INPUT_ZONES = "INPUT_ZONES"
    INPUT_SLOPE = "INPUT_SLOPE"
    INPUT_TPI = "INPUT_TPI"
    INPUT_ASPECT = "INPUT_ASPECT"
    INPUT_WATER_DIST = "INPUT_WATER_DIST"
    INPUT_ALLUVIAL = "INPUT_ALLUVIAL"
    INPUT_CITATION_DB = "INPUT_CITATION_DB"
    OUTPUT_DIR = "OUTPUT_DIR"

    OUTPUT_EVIDENCE = "OUTPUT_EVIDENCE"

    def createInstance(self):
        return CitationMatcherAlgorithm()

    def name(self):
        return "citation_matcher"

    def displayName(self):
        return "07. 출처 매칭"

    def group(self):
        return "고지형분석"

    def groupId(self):
        return "paleo_analysis"

    def shortHelpString(self):
        return "1·2등급 잠재구역의 지형 통계를 논문 규칙과 매칭해 근거 JSON을 생성합니다."

    def initAlgorithm(self, config=None):
        self.addParameter(
            QgsProcessingParameterVectorLayer(
                self.INPUT_ZONES,
                "Input zones",
                [QgsProcessing.TypeVectorPolygon],
            )
        )
        self.addParameter(
            QgsProcessingParameterRasterLayer(
                self.INPUT_SLOPE,
                "Input slope raster",
            )
        )
        self.addParameter(
            QgsProcessingParameterRasterLayer(
                self.INPUT_TPI,
                "Input TPI raster",
            )
        )
        self.addParameter(
            QgsProcessingParameterRasterLayer(
                self.INPUT_ASPECT,
                "Input aspect raster",
            )
        )
        self.addParameter(
            QgsProcessingParameterRasterLayer(
                self.INPUT_WATER_DIST,
                "Input water distance raster",
                optional=True,
            )
        )
        self.addParameter(
            QgsProcessingParameterVectorLayer(
                self.INPUT_ALLUVIAL,
                "Input alluvial zones",
                [QgsProcessing.TypeVectorAnyGeometry],
                optional=True,
            )
        )
        self.addParameter(
            QgsProcessingParameterFile(
                self.INPUT_CITATION_DB,
                "Citation database (.json)",
                extension="json",
            )
        )
        self.addParameter(
            QgsProcessingParameterFolderDestination(
                self.OUTPUT_DIR,
                "Output directory",
            )
        )
        self.addOutput(QgsProcessingOutputFile(self.OUTPUT_EVIDENCE, "Evidence report"))

    def processAlgorithm(self, parameters, context, feedback):
        zones_layer = self.parameterAsVectorLayer(parameters, self.INPUT_ZONES, context)
        slope_layer = self.parameterAsRasterLayer(parameters, self.INPUT_SLOPE, context)
        tpi_layer = self.parameterAsRasterLayer(parameters, self.INPUT_TPI, context)
        aspect_layer = self.parameterAsRasterLayer(parameters, self.INPUT_ASPECT, context)
        water_layer = self.parameterAsRasterLayer(parameters, self.INPUT_WATER_DIST, context)
        _alluvial_layer = self.parameterAsVectorLayer(parameters, self.INPUT_ALLUVIAL, context)
        citation_db_path = Path(self.parameterAsString(parameters, self.INPUT_CITATION_DB, context))
        output_dir = Path(self.parameterAsString(parameters, self.OUTPUT_DIR, context))

        if zones_layer is None:
            raise QgsProcessingException("A valid zones vector layer is required.")
        if slope_layer is None:
            raise QgsProcessingException("A valid slope raster layer is required.")
        if tpi_layer is None:
            raise QgsProcessingException("A valid TPI raster layer is required.")
        if aspect_layer is None:
            raise QgsProcessingException("A valid aspect raster layer is required.")
        if not citation_db_path.is_file():
            raise QgsProcessingException(f"Citation database JSON was not found: {citation_db_path}")

        output_dir.mkdir(parents=True, exist_ok=True)

        try:
            with citation_db_path.open("r", encoding="utf-8") as handle:
                citation_db = json.load(handle)
        except (OSError, json.JSONDecodeError) as exc:
            raise QgsProcessingException(f"Failed to load citation database JSON: {citation_db_path}") from exc

        zones_dataset = ogr.Open(zones_layer.source())
        if zones_dataset is None:
            raise QgsProcessingException(f"Could not open zones dataset with OGR: {zones_layer.source()}")

        zones_ogr_layer = zones_dataset.GetLayer()
        if zones_ogr_layer is None:
            zones_dataset = None
            raise QgsProcessingException(f"Could not read zones layer from: {zones_layer.source()}")

        slope_dataset = gdal.Open(slope_layer.source())
        tpi_dataset = gdal.Open(tpi_layer.source())
        aspect_dataset = gdal.Open(aspect_layer.source())
        water_dataset = gdal.Open(water_layer.source()) if water_layer is not None else None

        raster_sources = {
            "slope": slope_dataset,
            "tpi": tpi_dataset,
            "aspect": aspect_dataset,
        }
        missing_rasters = [name for name, dataset in raster_sources.items() if dataset is None]
        if missing_rasters:
            zones_dataset = None
            raise QgsProcessingException(
                f"Could not open raster dataset(s) with GDAL: {', '.join(missing_rasters)}"
            )

        try:
            evidence = []
            feature_total = zones_ogr_layer.GetFeatureCount() or 0
            matched_zone_count = 0

            for feature_index, feature in enumerate(zones_ogr_layer, start=1):
                if feedback.isCanceled():
                    break

                grade = _coerce_grade(feature.GetField("grade"))
                if grade not in (1, 2):
                    if feature_total:
                        feedback.setProgress(int(feature_index * 100 / feature_total))
                    continue

                geometry = feature.GetGeometryRef()
                matched_zone_count += 1

                zone_stats = {
                    "mean_slope": _zonal_mean(slope_dataset, geometry),
                    "mean_tpi": _zonal_mean(tpi_dataset, geometry),
                    "mean_aspect": _zonal_mean(aspect_dataset, geometry),
                    "mean_water_distance": _zonal_mean(water_dataset, geometry) if water_dataset is not None else None,
                    "alluvial_zone": False,
                    "nearby_sites_same_era": False,
                }

                citations = match_citations(zone_stats, citation_db)
                evidence.append(
                    {
                        "zone_id": matched_zone_count,
                        "feature_id": feature.GetFID(),
                        "grade": grade,
                        "stats": zone_stats,
                        "citations": citations,
                    }
                )

                feedback.pushInfo(
                    f"Zone {matched_zone_count} (grade {grade}): matched {len(citations)} citation(s)"
                )
                if feature_total:
                    feedback.setProgress(int(feature_index * 100 / feature_total))

            evidence_path = output_dir / "evidence_report.json"
            with evidence_path.open("w", encoding="utf-8") as handle:
                json.dump(evidence, handle, ensure_ascii=False, indent=2)

            feedback.pushInfo(f"Saved citation evidence report to {evidence_path}")
            feedback.setProgress(100)
        finally:
            water_dataset = None
            aspect_dataset = None
            tpi_dataset = None
            slope_dataset = None
            zones_dataset = None

        return {
            self.OUTPUT_EVIDENCE: str(evidence_path),
        }
