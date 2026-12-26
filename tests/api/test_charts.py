"""The two endpoints that need no account. They touch no database, so nothing about a birth can be saved."""

import json
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest
from medhodya.config import get_settings
from medhodya.limits import Limit
from medhodya.services.places import _index

CHART, PLACES = "/api/v1/charts/calculate", "/api/v1/places/search"
PUNE = {"latitude": 18.5196, "longitude": 73.8554, "timezone": "Asia/Kolkata"}
BIRTH = {"birth_date": "1990-05-17", "local_time": "06:30:00", "accuracy": "exact", **PUNE}
REFERENCE = json.loads((Path(__file__).parents[1] / "golden/reference_charts.json").read_text())["charts"]


@pytest.fixture(autouse=True)
def fresh_limits(monkeypatch, clock):
    """Every test comes from the same address, so each starts with a clean count."""
    monkeypatch.setattr("medhodya.limits.time.monotonic", clock.__next__)


def find(client, query: str) -> list[dict]:
    r = client.post(PLACES, json={"query": query})
    assert r.status_code == 200, r.text
    return r.json()


@pytest.mark.parametrize(
    ("query", "name", "region"),
    [
        ("Pune", "Pune", "Maharashtra"),
        ("  jaipur, rajasthan", "Jaipur", "Rajasthan"),
        ("पुणे", "Pune", "Maharashtra"),
        ("वाराणसी", "Varanasi", "Uttar Pradesh"),
        ("Banaras", "Varanasi", "Uttar Pradesh"),
        ("Bombay", "Mumbai", "Maharashtra"),
        ("मुजफ्फरपुर", "Muzaffarpur", "Bihar"),  # typed without the dots
        ("मुज़फ़्फ़रपुर", "Muzaffarpur", "Bihar"),
        ("Hyderabad", "Hyderabad", "Telangana"),  # before the one in Sindh
        ("Leh", "Leh", "Ladakh"),
        ("London", "London", "England"),
    ],
)
def test_places_are_found_in_either_script(client, query, name, region):
    first = find(client, query)[0]
    assert (first["name"], first["region"]) == (name, region)


def test_place_search_limits(client):
    assert find(client, "qqqqzzzz") == [] and find(client, ",,") == []
    assert len(find(client, "ra")) == 8
    assert client.post(PLACES, json={"query": "x" * 81}).status_code == 422


def test_place_file_is_sound():
    _, places = _index()
    india = [p for p in places if p.country == "IN"]
    assert len(places) > 35_000 and len(india) > 7_000
    assert {p.timezone for p in india} == {"Asia/Kolkata"}
    assert all(p.region and p.region_hi for p in india)
    assert all(6 < p.latitude < 36 and 68 < p.longitude < 98 for p in india)


@pytest.mark.parametrize("n", range(0, 200, 20))
def test_charts_match_the_independent_reference(client, n):
    expected = REFERENCE[n]
    day, clock = expected["utc"].split("T")
    birth = {"birth_date": day, "local_time": clock, "accuracy": "exact", "timezone": "UTC"}
    r = client.post(
        CHART, json={**birth, "latitude": expected["latitude"], "longitude": expected["longitude"]}
    )
    chart = r.json()
    assert r.status_code == 200, r.text
    planets = {k.removesuffix("_mean"): v for k, v in expected["planets"].items() if k != "rahu_true"}
    assert set(planets) == set(chart["planets"]) - {"ketu"}
    for name, want in [("lagna", expected["ascendant"]), *planets.items()]:
        got = chart["ascendant"] if name == "lagna" else chart["planets"][name]
        for field in ("sign", "nakshatra", "pada", "d9", "d10"):
            assert got[field] == want[field], (name, field)
        if name != "lagna":
            assert got["house"] == (got["sign"] - chart["ascendant"]["sign"]) % 12 + 1


def test_clock_time_and_settings_are_reported(client):
    chart = client.post(CHART, json=BIRTH).json()
    assert chart["utc"] == "1990-05-17T01:00:00Z" and chart["utc_offset_seconds"] == 19800
    assert (chart["ayanamsa"], chart["house_system"], chart["node_type"]) == ("lahiri", "whole_sign", "mean")
    assert "input_hash" not in chart


def test_dasha_periods(client):
    reply = client.post(CHART, json=BIRTH, headers={"Accept-Encoding": "gzip"})
    assert reply.headers["content-encoding"] == "gzip"
    dasha = reply.json()["dasha"]
    assert dasha["year_days"] == 365.25 and dasha["shift_days"] == 0
    first, second = dasha["periods"][:2]
    assert first["start"] <= "1990-05-17T01:00:00Z" < first["end"] == second["start"]
    assert len(second["periods"]) == 9 and len(second["periods"][0]["periods"]) == 9
    unknown = client.post(CHART, json={**BIRTH, "local_time": None, "accuracy": "unknown"}).json()
    assert unknown["dasha"] is None


def test_yogas(client, unreviewed, monkeypatch):
    monkeypatch.setattr(get_settings(), "show_candidate_readings", False)
    withheld = client.post(CHART, json=BIRTH).json()["yogas"]["found"]
    monkeypatch.setattr(get_settings(), "show_candidate_readings", True)
    yogas = client.post(CHART, json=BIRTH).json()["yogas"]
    assert yogas["rules_version"] == "yogas-2026.1" and yogas["found"]
    assert all(
        y["certain"] and set(y) == {"name", "planets", "exceptions", "certain", "approved"}
        for y in yogas["found"]
    )
    assert all(y["approved"] for y in yogas["found"]) and not any(y["approved"] for y in withheld)
    unknown = client.post(CHART, json={**BIRTH, "local_time": None, "accuracy": "unknown"}).json()
    assert unknown["yogas"] is None
    assert unknown["ashtakavarga"] is None
    assert unknown["shadbala"] is None
    known = client.post(CHART, json=BIRTH).json()
    assert len(known["shadbala"]["planets"]) == 7 and known["shadbala"]["certain"]
    points = known["ashtakavarga"]
    assert sum(points["totals"]) == 337 and len(points["points"]) == 7 and points["certain"]


def test_unknown_time_gives_no_lagna_or_houses(client):
    chart = client.post(CHART, json={**BIRTH, "local_time": None, "accuracy": "unknown"}).json()
    assert chart["ascendant"] is None and chart["warnings"] == ["birth_time_unknown"]
    assert all(p["house"] is None for p in chart["planets"].values())
    assert chart["planets"]["moon"]["degree"] is None  # it moves about 13 degrees in a day


def test_rough_time_lists_what_may_change(client):
    r = client.post(CHART, json={**BIRTH, "accuracy": "approximate", "uncertainty_minutes": 120})
    assert len(r.json()["ascendant"]["varies"]["sign"]) > 1


@pytest.mark.parametrize(
    ("change", "code"),
    [
        ({"birth_date": (datetime.now(UTC).date() + timedelta(days=3)).isoformat()}, "birth_in_future"),
        ({"birth_date": "1799-12-31"}, "date_out_of_range"),
        ({"latitude": 78.2}, "polar_latitude"),
        (
            {"birth_date": "2020-03-29", "local_time": "01:30:00", "timezone": "Europe/London"},
            "time_skipped",
        ),
        ({"timezone": "private/value"}, "birth_invalid"),
        ({"timezone": "../../etc/passwd"}, "birth_invalid"),
        ({"local_time": None}, "birth_invalid"),
        ({"local_time": "06:30:00+05:30"}, "invalid_request"),
        ({"birth_date": "1990-02-31"}, "invalid_request"),
        ({"latitude": 91}, "invalid_request"),
        ({"accuracy": "approximate", "uncertainty_minutes": 100_000}, "invalid_request"),
        ({"name": "private-value"}, "invalid_request"),
    ],
)
def test_impossible_births_are_refused_without_echoing_them(client, change, code):
    r = client.post(CHART, json={**BIRTH, **change})
    assert (r.status_code, r.json()["error"]["code"]) == (422, code)
    for private in ("private", "passwd", "1990", "18.51", "78.2"):
        assert private not in r.text


def test_a_birth_today_is_allowed(client):
    today = date.today().isoformat()
    assert client.post(CHART, json={**BIRTH, "birth_date": today, "local_time": "00:01"}).status_code == 200


def test_birth_details_are_not_logged(client, caplog):
    with caplog.at_level("DEBUG"):
        client.post(CHART, json=BIRTH)
        client.post(CHART, json={**BIRTH, "latitude": 78.2468})
        client.post(PLACES, json={"query": "Muzaffarpur"})
    logged = str([r.__dict__ for r in caplog.records if r.name.startswith("medhodya")])
    assert logged.count("/charts/calculate") >= 2
    for private in ("1990", "06:30", "18.5196", "78.2468", "uzaffar"):
        assert private not in logged


def test_too_many_requests(client, monkeypatch, clock):
    now = [next(clock)]
    monkeypatch.setattr("medhodya.limits.time.monotonic", lambda: now[0])
    codes = [client.post(CHART, json={}).status_code for _ in range(61)]
    assert codes == [422] * 60 + [429]
    r = client.post(CHART, json=BIRTH)
    assert r.json()["error"]["code"] == "too_many_requests" and 0 < int(r.headers["retry-after"]) <= 61
    now[0] += 61
    assert client.post(CHART, json=BIRTH).status_code == 200


def test_the_limit_forgets_old_addresses(monkeypatch):
    monkeypatch.setattr("medhodya.limits.MAX_ADDRESSES", 2)
    limit = Limit(5)
    for host in "abc":
        limit(type("R", (), {"client": type("C", (), {"host": host})})())
    assert list(limit._calls._used) == ["b", "c"]
