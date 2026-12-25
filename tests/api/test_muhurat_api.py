"""The Muhurat endpoint. The times themselves are checked in tests/engine/test_muhurat.py."""

from typing import get_args

import pytest
from medhodya.routes.muhurat import Search
from medhodya_engine.muhurat import OCCASIONS

URL = "/api/v1/muhurat"
SEARCH = {
    "occasion": "shop", "date": "2027-02-01", "days": 28,
    "latitude": 28.6139, "longitude": 77.209, "timezone": "Asia/Kolkata",
}  # fmt: skip


def test_a_month_in_delhi(client):
    r = client.post(URL, json=SEARCH)
    assert r.status_code == 200
    found = r.json()
    assert found["rules_version"] == "muhurat-2026.1" and found["closed"] == []
    day = found["days"][0]
    assert day["sunrise"].endswith("Z") and day["sunrise"] <= day["times"][0]["start"] < day["sunset"]


def test_every_occasion_can_be_asked_for():
    assert set(get_args(Search.model_fields["occasion"].annotation)) == set(OCCASIONS)


@pytest.mark.parametrize(
    "change, code",
    [
        ({"occasion": "war"}, "invalid_request"),
        ({"days": 93}, "invalid_request"),
        ({"date": "2100-12-20"}, "date_out_of_range"),
        ({"latitude": 70}, "polar_latitude"),
        ({"timezone": "../../etc/passwd"}, "invalid_request"),
        ({"name": "private-value"}, "invalid_request"),
    ],
)
def test_searches_it_cannot_answer(client, change, code):
    r = client.post(URL, json={**SEARCH, **change})
    assert (r.status_code, r.json()["error"]["code"]) == (422, code)
    assert "private" not in r.text and "passwd" not in r.text


def test_requests_are_limited_and_the_place_is_not_logged(client, caplog):
    with caplog.at_level("DEBUG"):
        client.post(URL, json={**SEARCH, "days": 1})
        seen = {client.post(URL, json={**SEARCH, "date": "x"}).status_code for _ in range(20)}
    assert seen == {422, 429}
    assert "28.6139" not in caplog.text and "77.209" not in caplog.text
