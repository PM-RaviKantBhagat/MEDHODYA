"""Life Journey and Career use only MEDHODYA's own engine, and say when a birth time is missing."""

from pathlib import Path

import pytest
from medhodya.config import get_settings
from test_charts import BIRTH, CHART

UNKNOWN = {**BIRTH, "local_time": None, "accuracy": "unknown"}


def test_life_journey_periods_are_the_charts_own(client):
    report = client.post("/api/v1/life-journey", json=BIRTH)
    assert report.status_code == 200
    ours = {
        (p["lord"], p["start"], p["end"]) for p in client.post(CHART, json=BIRTH).json()["dasha"]["periods"]
    }
    timelines = report.json()["timelines"]
    assert [(t["direction"], t["years"]) for t in timelines] == [
        ("past", 15),
        ("future", 1),
        ("future", 5),
        ("future", 10),
    ]
    for t in timelines:
        assert t["periods"]
        assert {(p["lord"], p["start"], p["end"]) for p in t["periods"]} <= ours


def test_life_journey_without_a_birth_time_has_no_dates(client):
    report = client.post("/api/v1/life-journey", json=UNKNOWN)
    assert report.status_code == 200
    assert report.json()["timelines"] == []


def test_career_without_a_birth_time_has_no_dates(client):
    report = client.post("/api/v1/career-analysis", json=UNKNOWN)
    assert report.status_code == 200
    assert report.json()["forecasts"] == []
    assert report.json()["work"] is None


def test_career_gives_the_book_rule_once_it_may_be_shown(client, unreviewed, monkeypatch):
    monkeypatch.setattr(get_settings(), "show_candidate_readings", False)
    hidden = client.post("/api/v1/career-analysis", json=BIRTH).json()
    assert hidden["work"] is None and hidden["work_withheld"]
    monkeypatch.setattr(get_settings(), "show_candidate_readings", True)
    report = client.post("/api/v1/career-analysis", json=BIRTH).json()
    assert [(x["kind"], x["counted_from"], x["planet"]) for x in report["work"]["sources"]] == [
        ("tenth", "lagna", "mars")
    ]
    assert [f["years"] for f in report["forecasts"]] == [5, 10]
    assert {p["level"] for p in report["forecasts"][1]["periods"]} == {"Mahadasha", "Antardasha"}


@pytest.mark.parametrize("word", ["httpx", "requests", "urllib"])
def test_no_public_page_calls_another_service(word):
    routes = Path(__file__).parents[2] / "apps/api/medhodya/routes"
    assert not [f.name for f in routes.glob("*.py") if f"import {word}" in f.read_text()]
