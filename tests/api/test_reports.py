"""Reports on one topic. What they say of a person comes from the engine and from approved rules, or is not said."""

import json
import re
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest
from medhodya import rules
from medhodya.config import get_settings
from medhodya.predict.topics import TOPICS
from test_charts import BIRTH

REPORTS = "/api/v1/reports"


@pytest.fixture(autouse=True)
def as_for_users(stack, unreviewed, monkeypatch, clock):
    monkeypatch.setattr(get_settings(), "show_candidate_readings", False)
    monkeypatch.setattr("medhodya.limits.time.monotonic", clock.__next__)


def get(client, topic, birth=BIRTH, language="en", **more) -> dict:
    r = client.post(REPORTS, json={"birth": birth, "topic": topic, "language": language, **more})
    assert r.status_code == 200, r.text
    return r.json()


@pytest.mark.parametrize("topic", TOPICS)
def test_before_approval_a_report_has_observations_and_no_words_on_the_person(client, topic):
    r = get(client, topic)
    assert r["interpretation"] == r["supporting"] == r["conflicting"] == []
    assert r["review"]["approved"] == 0 and r["review"]["status"] in ("none_approved", "no_rules")
    assert {"no_rules_approved", "not_science"} <= set(r["limits"])
    assert len(r["placements"]) == 9 and r["evidence"] and r["periods"]
    held_back = {p["en"] for rule in rules.rules().values() for p in rule.interpretation if len(p["en"]) > 25}
    own = json.dumps({k: v for k, v in r.items() if k != "evidence"}, ensure_ascii=False)
    assert not [text for text in held_back if text in own]
    for rule in r["rules"]:
        assert rule["id"] in rules.rules() and rule["verse"] and not rule["approved"]


def test_the_positions_are_the_engines(client):
    chart = client.post("/api/v1/charts/calculate", json=BIRTH).json()
    r = get(client, "chart")
    assert {p["planet"]: p["sign"] for p in r["placements"]} == {
        n: p["sign"] for n, p in chart["planets"].items()
    }
    assert r["lagna"] == chart["ascendant"]["sign"] and r["lagna_d9"] == chart["ascendant"]["d9"]
    c = r["conventions"]
    assert c["engine_version"] == chart["engine_version"] and re.fullmatch(r"[0-9a-f]{64}", c["input_hash"])
    assert (c["ayanamsa"], c["house_system"], c["node_type"]) == ("lahiri", "whole_sign", "mean")
    assert c["calculated_at"] and r["report_version"]
    assert [d["division"] for d in r["divisions"]] == [2, 3, 4, 7, 12, 16, 20, 24, 27, 60]
    assert {40, 45} <= set(r["divisions_withheld"])


def test_spans_of_years(client):
    now = datetime.now(UTC)
    at = lambda s: datetime.fromisoformat(s)  # noqa: E731
    for years in (1, 5, 10):
        r = get(client, "outlook", years=years)
        assert r["years"] == years and len({t["at"] for t in r["transits"]}) == years + 1
        assert at(r["periods"][0]["start"]) <= now and at(r["periods"][-1]["end"]) >= now + timedelta(
            days=365 * years
        )
    past = get(client, "timeline")
    assert past["years"] == 15 and past["transits"] == []
    assert all(at(p["start"]) <= now + timedelta(minutes=1) for p in past["periods"])


def test_without_a_time_nothing_that_needs_one(client):
    r = get(client, "career", {**BIRTH, "accuracy": "unknown", "local_time": None})
    assert r["lagna"] is None and r["lagna_d9"] is None and r["houses"] == [] and r["periods"] == []
    assert all(p["house"] is None for p in r["placements"]) and "time_unknown" in r["limits"]
    assert get(client, "chart", {**BIRTH, "accuracy": "unknown", "local_time": None})["divisions"] == []
    rough = get(client, "career", {**BIRTH, "accuracy": "approximate", "uncertainty_minutes": 10})
    assert "time_rough" in rough["limits"] and rough["birth"]["shift_days"] > 0


def test_a_second_person_only_for_marriage(client):
    other = {**BIRTH, "birth_date": "1992-02-02"}
    assert get(client, "marriage")["match"] is None
    pair = get(client, "marriage", partner=other)
    points = client.post("/api/v1/matching", json={"bride": BIRTH, "groom": other}).json()
    assert pair["match"]["lowest"] == points["lowest"] and "partner_missing" not in pair["limits"]
    assert get(client, "career", partner=other)["match"] is None


def test_an_approved_rule_speaks_with_its_source_and_both_sides(client, monkeypatch):
    waiting = get(client, "personal")["rules"]
    name = next(
        r["id"] for r in waiting if len({p["mark"] for p in rules.rules()[r["id"]].interpretation}) > 1
    )
    active = replace(rules.rules()[name], status="active", reviewer="someone")
    monkeypatch.setattr(rules, "rules", lambda: {**rules.candidates(), name: active})
    assert get(client, "chart")["interpretation"] == []  # its school is not shown yet
    monkeypatch.setattr(rules, "traditions", lambda: frozenset({"varahamihira"}))
    for language in ("en", "hi"):
        r = get(client, "chart", language=language)
        assert {s["rule"] for s in r["interpretation"]} == {name} and r["review"][
            "status"
        ] == "partly_approved"
        assert {s["text"] for s in r["interpretation"]} <= {p[language] for p in active.interpretation}
        assert r["supporting"] and "some_rules_waiting" in r["limits"]


def test_a_career_rule_speaks_only_of_the_planet_found(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "show_candidate_readings", True)
    for language, line in (("en", "Mars: wealth comes from an enemy."), ("hi", None)):
        said = get(client, "career", language=language)["interpretation"]
        work = [s for s in said if s["rule"] == "brihat-jataka.work.tenth"]
        assert len(work) == 1 and work[0]["planets"] == ["mars"] and line in (work[0]["text"], None)


def test_bad_details_are_refused_without_repeating_them(client):
    for birth in ({**BIRTH, "birth_date": "2990-05-17"}, {**BIRTH, "latitude": 91}, {**BIRTH, "name": "x"}):
        r = client.post(REPORTS, json={"birth": birth, "topic": "career", "language": "en"})
        assert r.status_code == 422 and "05-17" not in r.text and "18.5" not in r.text
    assert client.post(REPORTS, json={"birth": BIRTH, "topic": "death", "language": "en"}).status_code == 422


def test_the_limit(client, monkeypatch, clock):
    now = next(clock)
    monkeypatch.setattr("medhodya.limits.time.monotonic", lambda: now)
    body = {"birth": BIRTH, "topic": "dasha", "language": "en"}
    assert [client.post(REPORTS, json=body).status_code for _ in range(11)][-1] == 429
