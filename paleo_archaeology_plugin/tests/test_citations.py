from paleo_archaeology_plugin.core.citations import match_citations


FIXTURE_DB = {
    "rules": [
        {
            "id": "rule_001",
            "conditions": {
                "slope_min": 3,
                "slope_max": 8,
                "water_distance_max": 300,
                "tpi": "positive",
            },
        },
        {
            "id": "rule_003",
            "conditions": {
                "tpi": "strongly_positive",
                "slope_max": 15,
            },
        },
        {
            "id": "rule_default",
            "conditions": {},
        },
    ]
}


def test_matches_slope_water_tpi():
    zone_stats = {
        "mean_slope": 5,
        "mean_water_distance": 200,
        "mean_tpi": 0.3,
    }

    result = match_citations(zone_stats, FIXTURE_DB)

    assert [rule["id"] for rule in result] == ["rule_001"]


def test_matches_strongly_positive_tpi():
    zone_stats = {
        "mean_slope": 10,
        "mean_tpi": 1.5,
    }

    result = match_citations(zone_stats, FIXTURE_DB)

    assert [rule["id"] for rule in result] == ["rule_003"]


def test_fallback_to_default():
    zone_stats = {
        "mean_slope": 40,
        "mean_water_distance": 5000,
        "mean_tpi": -2,
    }

    result = match_citations(zone_stats, FIXTURE_DB)

    assert [rule["id"] for rule in result] == ["rule_default"]


def test_multiple_matches():
    zone_stats = {
        "mean_slope": 5,
        "mean_water_distance": 200,
        "mean_tpi": 1.5,
    }

    result = match_citations(zone_stats, FIXTURE_DB)

    assert len(result) >= 2
    assert {rule["id"] for rule in result} == {"rule_001", "rule_003"}
