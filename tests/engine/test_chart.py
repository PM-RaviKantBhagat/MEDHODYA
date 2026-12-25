"""200 charts against Swiss Ephemeris, and what happens when the birth time is not certain."""

import json
import socket
from dataclasses import replace
from datetime import date, datetime, time
from pathlib import Path

import pytest
from medhodya_engine import BirthInput, Chart, calculate, load_conventions, zodiac
from medhodya_engine.astronomy import PLANETS

REFERENCE = json.loads((Path(__file__).parents[1] / "golden/reference_charts.json").read_text("utf-8"))[
    "charts"
]
# Pass marks from docs/TESTING_STRATEGY.md, in arcseconds
LIMITS = dict.fromkeys(PLANETS, 1.0) | {"moon": 3.0, "ascendant": 3.0}
FIELDS = ("sign", "nakshatra", "pada", "d9", "d10")
TRUE_NODE = replace(load_conventions(), node_type="true")


def apart(a: float, b: float) -> float:
    return abs((a - b + 180) % 360 - 180) * 3600


def chart_of(case: dict, conventions=None) -> Chart:
    utc = datetime.fromisoformat(case["utc"])
    birth = BirthInput(utc.date(), case["latitude"], case["longitude"], "Etc/UTC", utc.time())
    return calculate(birth, conventions)


def test_there_are_200_reference_charts():
    assert len(REFERENCE) == 200 and len({c["utc"] for c in REFERENCE}) == 200


@pytest.mark.parametrize("case", REFERENCE, ids=lambda c: f"{c['kind']}-{c['utc']}")
def test_reference_chart(case):
    chart = chart_of(case)
    lagna = case["ascendant"]
    for name, found in {**chart.planets, "ascendant": chart.ascendant}.items():
        if name == "ketu":
            continue  # no separate reference; checked against Rahu below
        expected = lagna if name == "ascendant" else case["planets"][name]
        assert apart(found.longitude, expected["longitude"]) < LIMITS[name], name
        assert {f: getattr(found, f) for f in FIELDS} == {f: expected[f] for f in FIELDS}, name
        assert found.varies == {}
        if name != "ascendant":
            assert found.speed == pytest.approx(expected["speed"], abs=1e-3), name
            assert found.retrograde == (expected["speed"] < 0), name
            assert found.house == (expected["sign"] - lagna["sign"]) % 12 + 1, name
    assert apart(chart.planets["ketu"].longitude, chart.planets["rahu"].longitude) == pytest.approx(
        180 * 3600
    )
    true_rahu = chart_of(case, TRUE_NODE).planets["rahu"].longitude
    assert apart(true_rahu, case["planets"]["rahu_true"]["longitude"]) < 1.0


SOMEONE = {"birth_date": date(1990, 5, 17), "latitude": 18.52, "longitude": 73.86, "timezone": "Asia/Kolkata"}


def at(clock: time, **more) -> Chart:
    return calculate(BirthInput(**SOMEONE, local_time=clock, **more))


def test_approximate_time_lists_everything_that_could_change():
    about = at(time(6, 30), accuracy="approximate", uncertainty_minutes=15)
    minutes = [at(time(6, m)) for m in range(15, 46)]
    for name in (*PLANETS, "ascendant"):
        pick = lambda c, n=name: c.ascendant if n == "ascendant" else c.planets[n]  # noqa: E731
        for field in (*FIELDS, "house"):
            values = {getattr(pick(c), field) for c in minutes}
            listed = pick(about).varies.get(field)
            assert (set(listed) if listed else {getattr(pick(about), field)}) == values, (name, field)
    assert about.ascendant.longitude == at(time(6, 30)).ascendant.longitude
    assert "birth_time_approximate" in about.warnings


def test_unknown_time_never_shows_one_answer_for_what_is_not_settled():
    chart = calculate(BirthInput(**SOMEONE, accuracy="unknown"))
    assert chart.ascendant is None and chart.houses() == {} and not chart.has_birth_time
    assert "birth_time_unknown" in chart.warnings
    for name, planet in chart.planets.items():
        assert planet.house is None
        for field in FIELDS:
            during_day = {getattr(at(time(h)).planets[name], field) for h in range(24)}
            if field in planet.varies:
                assert getattr(planet, field) is None and set(planet.varies[field]) >= during_day
            else:
                assert during_day == {getattr(planet, field)}
    moon = chart.planets["moon"]
    assert set(moon.varies["sign"]) == {10, 11} and moon.longitude is None and moon.degree is None


def test_houses_run_from_the_lagna():
    chart = at(time(6, 30))
    assert list(chart.houses()) == list(range(1, 13)) and sorted(chart.houses().values()) == list(
        range(1, 13)
    )
    assert chart.houses()[1] == chart.ascendant.sign


def test_near_an_edge_is_flagged():
    flagged = [p for c in map(chart_of, REFERENCE) for p in c.planets.values() if p.near_boundary]
    assert flagged and all(zodiac.distance_to_edge(p.longitude) < 60 for p in flagged)


def test_same_input_same_result_without_a_network(monkeypatch):
    first = at(time(6, 30))
    monkeypatch.setattr(socket, "socket", lambda *a, **k: pytest.fail("the engine used the network"))
    assert at(time(6, 30)) == first
    assert at(time(6, 31)).input_hash != first.input_hash
    assert first.convention_version == "2026.2" and "DE440" in first.ephemeris_version


def test_old_births_use_earth_rotation_time():
    """Without this, the Lagna of a birth in 1900 would be about 11 arcminutes out."""
    from medhodya_engine.astronomy import times

    t = times([datetime(1900, 1, 1), datetime(1971, 12, 31), datetime(1972, 1, 1)])
    assert abs(t.ut1[0] - 2415020.5) * 86400 < 0.001
    assert abs((t.tt[2] - t.tt[1]) - 1) * 86400 < 0.1
