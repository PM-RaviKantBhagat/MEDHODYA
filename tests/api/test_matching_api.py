"""The matching endpoint. The points themselves are checked in tests/engine/test_matching.py."""

import pytest

URL = "/api/v1/matching"
DELHI = {"latitude": 28.6139, "longitude": 77.209, "timezone": "Asia/Kolkata"}
BRIDE = {"birth_date": "1995-03-04", "local_time": "06:30:00", "accuracy": "exact", **DELHI}
GROOM = {"birth_date": "1992-08-14", "local_time": "16:30:00", "accuracy": "exact", **DELHI}


@pytest.fixture(autouse=True)
def fresh_limits(monkeypatch, clock):
    monkeypatch.setattr("medhodya.limits.time.monotonic", clock.__next__)


def test_a_couple(client):
    r = client.post(URL, json={"bride": BRIDE, "groom": GROOM})
    assert r.status_code == 200, r.text
    found = r.json()
    assert found["lowest"] == found["highest"] == sum(k["points"] for k in found["kootas"]) == 15.5
    assert len(found["kootas"]) == 8 and sum(k["most"] for k in found["kootas"]) == 36
    assert found["bride"] == {"sign": 12, "nakshatra": 27, "pada": 1}


def test_an_unknown_time_gives_a_range(client):
    unknown = {**BRIDE, "local_time": None, "accuracy": "unknown"}
    found = client.post(URL, json={"bride": unknown, "groom": GROOM}).json()
    assert found["kootas"] == [] and found["bride"] is None and found["lowest"] < found["highest"]


@pytest.mark.parametrize("person", ["bride", "groom"])
@pytest.mark.parametrize(
    "change, code",
    [
        ({"birth_date": "1700-01-01"}, "date_out_of_range"),
        ({"birth_date": "2099-01-01"}, "birth_in_future"),
        ({"latitude": 70}, "polar_latitude"),
        ({"timezone": "Private/Value"}, "birth_invalid"),
        ({"name": "private-value"}, "invalid_request"),
    ],
)
def test_details_it_cannot_use_and_nothing_is_logged(client, caplog, person, change, code):
    couple = {"bride": BRIDE, "groom": GROOM}
    couple[person] = {**couple[person], **change}
    with caplog.at_level("DEBUG"):
        r = client.post(URL, json=couple)
    assert (r.status_code, r.json()["error"]["code"]) == (422, code)
    for private in ("rivate", "28.6139", "1992-08-14", "1995-03-04"):
        assert private not in r.text and private not in caplog.text


def test_requests_are_limited(client, monkeypatch, clock):
    now = next(clock)
    monkeypatch.setattr("medhodya.limits.time.monotonic", lambda: now)
    assert {client.post(URL, json={}).status_code for _ in range(61)} == {422, 429}
