"""Citation rule matching utilities for paleo-archaeology zone summaries."""

from collections.abc import Mapping
from typing import Any


def _check_condition(zone_stats: Mapping[str, Any], key: str, value: Any) -> bool:
    """Match a single citation rule condition against aggregated zone stats."""
    stat_key_map = {
        "slope_min": "mean_slope",
        "slope_max": "mean_slope",
        "water_distance_min": "mean_water_distance",
        "water_distance_max": "mean_water_distance",
        "aspect_min": "mean_aspect",
        "aspect_max": "mean_aspect",
    }

    if key in stat_key_map:
        stat_value = zone_stats.get(stat_key_map[key])
        if stat_value is None:
            return False
        if key.endswith("_min"):
            return stat_value >= value
        return stat_value <= value

    if key == "tpi":
        mean_tpi = zone_stats.get("mean_tpi")
        if mean_tpi is None:
            return False

        if value == "positive":
            return mean_tpi > 0
        if value == "strongly_positive":
            return mean_tpi > 0.5
        if value == "negative":
            return mean_tpi < 0
        return False

    if key in {"alluvial_zone", "nearby_sites_same_era"}:
        return zone_stats.get(key) == value

    return False


def match_citations(zone_stats: Mapping[str, Any], citation_db: Mapping[str, Any]) -> list[dict]:
    """Return every matching citation rule, or the default rule when none match."""
    matched_rules: list[dict] = []
    default_rule: dict | None = None

    for rule in citation_db.get("rules", []):
        if rule.get("id") == "rule_default":
            default_rule = rule
            continue

        conditions = rule.get("conditions", {})
        if all(_check_condition(zone_stats, key, value) for key, value in conditions.items()):
            matched_rules.append(rule)

    if matched_rules:
        return matched_rules
    if default_rule is not None:
        return [default_rule]
    return []
