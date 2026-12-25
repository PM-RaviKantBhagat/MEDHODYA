"""The Panchang endpoint. The numbers themselves are checked in tests/engine/test_panchang.py."""

import pytest

URL = "/api/v1/panchang"
DAY = {"date": "2026-12-25", "latitude": 28.6139, "longitude": 77.209, "timezone": "Asia/Kolkata"}


def test_a_day_in_delhi(client):
    r = client.post(URL, json=DAY)
    assert r.status_code == 200
    day = r.json()
    assert day["sunrise"] == "2026-12-25T01:41:21Z" and day["weekday"] == 6
    assert [t["number"] for t in day["tithi"]] == [17, 18]
    assert day["tithi"][0]["end"] == day["tithi"][1]["start"]
    assert day["month"] == {
        "amanta": 9, "purnimanta": 10, "adhika": False, "kshaya": False, "shaka_year": 1948, "vikram_year": 2083,
    }  # fmt: skip


@pytest.mark.parametrize(
    "change, code",
    [
        ({"date": "1700-01-01"}, "date_out_of_range"),
        ({"date": "2026-02-30"}, "invalid_request"),
        ({"latitude": 70}, "polar_latitude"),
        (
            {"date": "2026-06-21", "latitude": 65.9, "longitude": 25, "timezone": "Europe/Helsinki"},
            "no_sunrise",
        ),
        ({"timezone": "../../etc/passwd"}, "invalid_request"),
        ({"name": "private-value"}, "invalid_request"),
    ],
)
def test_days_it_cannot_answer(client, change, code):
    r = client.post(URL, json={**DAY, **change})
    assert (r.status_code, r.json()["error"]["code"]) == (422, code)
    assert "private" not in r.text and "passwd" not in r.text


def test_requests_are_limited_and_the_place_is_not_logged(client, caplog):
    with caplog.at_level("DEBUG"):
        seen = {client.post(URL, json={**DAY, "date": "x"}).status_code for _ in range(61)}
        client.post(URL, json=DAY)
    assert seen == {422, 429}
    assert "28.6139" not in caplog.text and "77.209" not in caplog.text
