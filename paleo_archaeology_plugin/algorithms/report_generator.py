from __future__ import annotations

import json
from collections.abc import Mapping
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING, Any

from qgis.core import (
    QgsProcessingAlgorithm,
    QgsProcessingException,
    QgsProcessingOutputFile,
    QgsProcessingParameterFile,
    QgsProcessingParameterFolderDestination,
    QgsProcessingParameterString,
)

if TYPE_CHECKING:
    from jinja2 import Environment


VARIABLE_LABELS = {
    "slope": "경사도",
    "tpi": "TPI",
    "water_distance": "수계 거리",
    "aspect": "사면향",
    "elevation": "상대 표고",
}

UNIT_LABELS = {
    "degree": "°",
    "meter": "m",
}

DEFAULT_GRADE_LABELS = {
    1: "시굴조사 강력 권고",
    2: "시굴조사 권고",
    3: "주의 관찰",
    4: "가능성 낮음",
}

DEFAULT_GRADE_RANGES = {
    1: "75-100",
    2: "55-75",
    3: "35-55",
    4: "0-35",
}

DEFAULT_ALLUVIAL_INFO = {
    "summary": "충적층 분포 구역이 확인되어 현 지형과 고지형의 불일치 가능성을 함께 검토할 필요가 있다.",
    "citation": "Zwertvaegher et al. 2013",
    "doi": "10.1002/gea.21426",
}

EVIDENCE_META_KEYS = {
    "project_title",
    "date",
    "area_m2",
    "crs",
    "dem_resolution",
    "alluvial_info",
    "nearby_sites",
    "search_radius",
    "trench_count",
    "trenches",
}


def _load_json_file(path: Path) -> Any:
    if not path.is_file():
        raise QgsProcessingException(f"JSON file was not found: {path}")

    try:
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        raise QgsProcessingException(f"Failed to load JSON file: {path}") from exc


def _split_evidence_payload(payload: Any) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)], {}

    if isinstance(payload, Mapping):
        for zone_key in ("evidence", "zones", "results"):
            zones = payload.get(zone_key)
            if isinstance(zones, list):
                break
        else:
            zones = []

        metadata = {}
        raw_metadata = payload.get("metadata")
        if isinstance(raw_metadata, Mapping):
            metadata.update(dict(raw_metadata))

        for key in EVIDENCE_META_KEYS:
            if key in payload and key not in metadata:
                metadata[key] = payload[key]

        return [item for item in zones if isinstance(item, dict)], metadata

    raise QgsProcessingException("Evidence JSON must be a list or an object containing an evidence list.")


def _format_optimal(info: Mapping[str, Any]) -> str:
    optimal_range = info.get("optimal_range")
    if isinstance(optimal_range, list) and len(optimal_range) >= 2:
        unit = UNIT_LABELS.get(str(info.get("unit", "")).lower(), str(info.get("unit", "")).strip())
        range_text = f"{optimal_range[0]}-{optimal_range[1]}"
        return f"{range_text} {unit}".strip()

    optimal = info.get("optimal")
    if optimal in (None, ""):
        return "-"

    if optimal == "positive":
        return "양의 지형지수"
    if optimal == "relative_mid":
        return "중위 상대 표고"

    return str(optimal)


def _build_weights_list(weights_payload: Mapping[str, Any]) -> list[dict[str, Any]]:
    variables = weights_payload.get("variables")
    if not isinstance(variables, Mapping):
        raise QgsProcessingException("Weights JSON must contain a 'variables' object.")

    weights_list = []
    for key, raw_info in variables.items():
        if not isinstance(raw_info, Mapping):
            continue

        try:
            weight = float(raw_info.get("weight", 0))
        except (TypeError, ValueError) as exc:
            raise QgsProcessingException(f"Invalid weight value for variable: {key}") from exc

        weights_list.append(
            {
                "name": VARIABLE_LABELS.get(key, key),
                "weight": weight,
                "weight_text": f"{weight * 100:.0f}%",
                "optimal": _format_optimal(raw_info),
                "citation": raw_info.get("citation") or "",
                "doi": raw_info.get("doi") or "",
            }
        )

    return weights_list


def _coerce_grade(value: Any) -> int | None:
    try:
        grade = int(value)
    except (TypeError, ValueError):
        return None

    if grade in (1, 2, 3, 4):
        return grade
    return None


def _count_grades(evidence: list[dict[str, Any]]) -> dict[int, int]:
    counts = {1: 0, 2: 0, 3: 0, 4: 0}
    for zone in evidence:
        grade = _coerce_grade(zone.get("grade"))
        if grade is not None:
            counts[grade] += 1
    return counts


def _build_grade_rows(
    weights_payload: Mapping[str, Any],
    grade_counts: Mapping[int, int],
) -> list[dict[str, Any]]:
    raw_grades = weights_payload.get("grades")
    grades_config = raw_grades if isinstance(raw_grades, Mapping) else {}

    rows = []
    for level in (1, 2, 3, 4):
        config = grades_config.get(str(level), {})
        if not isinstance(config, Mapping):
            config = {}

        min_score = config.get("min")
        max_score = config.get("max")
        if min_score is not None and max_score is not None:
            score_range = f"{min_score}-{max_score}"
        else:
            score_range = DEFAULT_GRADE_RANGES[level]

        rows.append(
            {
                "level": level,
                "score_range": score_range,
                "count": int(grade_counts.get(level, 0)),
                "label": config.get("label") or DEFAULT_GRADE_LABELS[level],
            }
        )

    return rows


def _format_number(value: Any, precision: int, suffix: str = "") -> str:
    if value in (None, ""):
        return "-"

    try:
        number = float(value)
    except (TypeError, ValueError):
        return "-"

    return f"{number:.{precision}f}{suffix}"


def _normalize_citation(raw_citation: Mapping[str, Any]) -> dict[str, str]:
    citation = raw_citation.get("citation") or "출처 미상"
    return {
        "label": str(raw_citation.get("label") or "근거"),
        "sentence": str(raw_citation.get("sentence") or "세부 설명이 제공되지 않았습니다."),
        "citation": str(citation),
        "doi": str(raw_citation.get("doi") or ""),
    }


def _prepare_evidence(evidence: list[dict[str, Any]]) -> list[dict[str, Any]]:
    prepared = []
    for index, zone in enumerate(evidence, start=1):
        raw_stats = zone.get("stats")
        stats = raw_stats if isinstance(raw_stats, Mapping) else {}
        citations = zone.get("citations")
        citation_list = citations if isinstance(citations, list) else []
        grade = _coerce_grade(zone.get("grade"))

        prepared.append(
            {
                "zone_id": zone.get("zone_id") or index,
                "grade": grade if grade is not None else "-",
                "stats": dict(stats),
                "stats_display": {
                    "mean_slope": _format_number(stats.get("mean_slope"), 1, "°"),
                    "mean_tpi": _format_number(stats.get("mean_tpi"), 2),
                    "mean_aspect": _format_number(stats.get("mean_aspect"), 1, "°"),
                    "mean_water_distance": _format_number(stats.get("mean_water_distance"), 0, "m"),
                },
                "citations": [
                    _normalize_citation(citation)
                    for citation in citation_list
                    if isinstance(citation, Mapping)
                ],
            }
        )

    return prepared


def _add_reference(
    references: list[dict[str, str]],
    seen: set[str],
    *,
    citation: str,
    doi: str,
) -> None:
    citation_text = citation.strip()
    doi_text = doi.strip()
    if not citation_text:
        return

    key = doi_text or citation_text
    if key in seen:
        return

    seen.add(key)
    references.append({"citation": citation_text, "doi": doi_text})


def _collect_references(
    weights_list: list[dict[str, Any]],
    evidence: list[dict[str, Any]],
) -> list[dict[str, str]]:
    seen: set[str] = set()
    references: list[dict[str, str]] = []

    for item in weights_list:
        _add_reference(
            references,
            seen,
            citation=str(item.get("citation") or ""),
            doi=str(item.get("doi") or ""),
        )

    for zone in evidence:
        for citation in zone.get("citations", []):
            _add_reference(
                references,
                seen,
                citation=str(citation.get("citation") or ""),
                doi=str(citation.get("doi") or ""),
            )

    return references


def _normalize_alluvial_info(
    value: Any,
    evidence: list[dict[str, Any]],
) -> dict[str, str] | None:
    if isinstance(value, Mapping):
        summary = value.get("summary") or value.get("description") or DEFAULT_ALLUVIAL_INFO["summary"]
        return {
            "summary": str(summary),
            "citation": str(value.get("citation") or DEFAULT_ALLUVIAL_INFO["citation"]),
            "doi": str(value.get("doi") or DEFAULT_ALLUVIAL_INFO["doi"]),
        }

    has_alluvial_zone = any(
        bool(zone.get("stats", {}).get("alluvial_zone"))
        for zone in evidence
        if isinstance(zone.get("stats"), Mapping)
    )
    if value or has_alluvial_zone:
        return dict(DEFAULT_ALLUVIAL_INFO)

    return None


def _normalize_nearby_sites(value: Any) -> list[dict[str, str]]:
    if not isinstance(value, list):
        return []

    sites = []
    for site in value:
        if not isinstance(site, Mapping):
            continue
        distance = site.get("distance")
        distance_text = _format_number(distance, 0) if distance not in (None, "") else "-"
        sites.append(
            {
                "name": str(site.get("name") or site.get("site_name") or "-"),
                "era": str(site.get("era") or "-"),
                "type": str(site.get("type") or site.get("site_type") or "-"),
                "distance": distance_text,
            }
        )
    return sites


def _coerce_text(value: Any, fallback: str) -> str:
    text = str(value).strip() if value is not None else ""
    return text or fallback


def _resolve_trench_count(metadata: Mapping[str, Any]) -> int:
    trench_count = metadata.get("trench_count")
    if trench_count is not None:
        try:
            return int(trench_count)
        except (TypeError, ValueError):
            return 0

    trenches = metadata.get("trenches")
    if isinstance(trenches, list):
        return len(trenches)

    return 0


def _create_template_environment() -> Environment:
    try:
        from jinja2 import Environment, FileSystemLoader, select_autoescape
    except ImportError as exc:
        raise QgsProcessingException("Jinja2 is required to generate the archaeological report.") from exc

    template_dir = Path(__file__).resolve().parents[1] / "templates"
    return Environment(
        loader=FileSystemLoader(str(template_dir)),
        autoescape=select_autoescape(["html", "xml"]),
        trim_blocks=True,
        lstrip_blocks=True,
    )


class ReportGeneratorAlgorithm(QgsProcessingAlgorithm):
    INPUT_EVIDENCE = "INPUT_EVIDENCE"
    INPUT_WEIGHTS = "INPUT_WEIGHTS"
    PROJECT_TITLE = "PROJECT_TITLE"
    OUTPUT_DIR = "OUTPUT_DIR"

    OUTPUT_REPORT = "OUTPUT_REPORT"

    def createInstance(self):
        return ReportGeneratorAlgorithm()

    def name(self):
        return "report_generator"

    def displayName(self):
        return "09. 보고서 생성"

    def group(self):
        return "고지형분석"

    def groupId(self):
        return "paleo_analysis"

    def shortHelpString(self):
        return "출처 매칭 결과와 가중치 JSON을 바탕으로 HTML 보고서를 생성합니다."

    def initAlgorithm(self, config=None):
        self.addParameter(
            QgsProcessingParameterFile(
                self.INPUT_EVIDENCE,
                "출처 매칭 결과 (evidence_report.json)",
                extension="json",
            )
        )
        self.addParameter(
            QgsProcessingParameterFile(
                self.INPUT_WEIGHTS,
                "가중치 파일 (weights_prehistoric.json)",
                extension="json",
            )
        )
        self.addParameter(
            QgsProcessingParameterString(
                self.PROJECT_TITLE,
                "프로젝트 제목",
                defaultValue="○○지구 고지형분석",
            )
        )
        self.addParameter(
            QgsProcessingParameterFolderDestination(
                self.OUTPUT_DIR,
                "출력 폴더",
            )
        )
        self.addOutput(QgsProcessingOutputFile(self.OUTPUT_REPORT, "HTML 보고서"))

    def processAlgorithm(self, parameters, context, feedback):
        evidence_path = Path(self.parameterAsString(parameters, self.INPUT_EVIDENCE, context))
        weights_path = Path(self.parameterAsString(parameters, self.INPUT_WEIGHTS, context))
        project_title = self.parameterAsString(parameters, self.PROJECT_TITLE, context)
        output_dir = Path(self.parameterAsString(parameters, self.OUTPUT_DIR, context))

        output_dir.mkdir(parents=True, exist_ok=True)

        feedback.pushInfo("Loading evidence and weight JSON files")
        evidence_payload = _load_json_file(evidence_path)
        weights_payload = _load_json_file(weights_path)

        evidence_rows, metadata = _split_evidence_payload(evidence_payload)
        weights_list = _build_weights_list(weights_payload)
        evidence = _prepare_evidence(evidence_rows)
        references = _collect_references(weights_list, evidence)
        grade_counts = _count_grades(evidence)
        grades = _build_grade_rows(weights_payload, grade_counts)

        context_data = {
            "project_title": _coerce_text(
                project_title or metadata.get("project_title"),
                "○○지구 고지형분석",
            ),
            "report_date": _coerce_text(metadata.get("date"), date.today().isoformat()),
            "area_m2": _coerce_text(metadata.get("area_m2"), "0"),
            "crs": _coerce_text(metadata.get("crs"), "EPSG:5186"),
            "dem_resolution": _coerce_text(metadata.get("dem_resolution"), "-"),
            "weights": weights_list,
            "alluvial_info": _normalize_alluvial_info(metadata.get("alluvial_info"), evidence_rows),
            "nearby_sites": _normalize_nearby_sites(metadata.get("nearby_sites")),
            "search_radius": _coerce_text(metadata.get("search_radius"), "1000"),
            "grades": grades,
            "evidence": evidence,
            "grade1_count": grade_counts[1],
            "grade2_count": grade_counts[2],
            "trench_count": _resolve_trench_count(metadata),
            "references": references,
        }

        try:
            template = _create_template_environment().get_template("report_template.html")
        except QgsProcessingException:
            raise
        except Exception as exc:
            raise QgsProcessingException("The report template could not be found.") from exc

        feedback.pushInfo("Rendering HTML report")
        html = template.render(**context_data)

        output_report = output_dir / "고지형분석_보고서.html"
        with output_report.open("w", encoding="utf-8") as handle:
            handle.write(html)

        feedback.pushInfo(f"Saved report to {output_report}")
        feedback.setProgress(100)

        return {
            self.OUTPUT_REPORT: str(output_report),
        }
