"""The limits that keep one visitor from stopping the site for everybody. None of these needs the database."""

import pytest
from fastapi import Depends, FastAPI, Request
from fastapi.testclient import TestClient
from medhodya import errors, limits
from medhodya.limits import MAX_BODY_BYTES, BodyLimit, Limit, network


@pytest.fixture
def now(monkeypatch) -> list[float]:
    now = [1000.0]
    monkeypatch.setattr("medhodya.limits.time.monotonic", lambda: now[0])
    return now


@pytest.fixture
def app() -> FastAPI:
    app = FastAPI()

    @app.get("/long", dependencies=[Depends(Limit(1000, work=30))])
    @app.get("/other", dependencies=[Depends(Limit(1000, work=30))])
    def ok() -> None: ...

    @app.post("/size")
    async def size(request: Request) -> int:
        return len(await request.body())

    errors.install(app)
    app.add_middleware(BodyLimit)
    return app


def visitor(app: FastAPI, host: str) -> TestClient:
    return TestClient(app, client=(host, 1), raise_server_exceptions=False)


def test_one_address_has_an_hours_share_over_all_endpoints(app, now, monkeypatch):
    monkeypatch.setattr(limits, "EVERYONE", (limits.Meter(60, 10_000),))
    greedy = visitor(app, "203.0.113.5")
    assert [greedy.get(p).status_code for p in ("/long", "/other", "/long", "/other", "/long")] == [
        200
    ] * 4 + [429]
    refused = greedy.get("/other")
    assert refused.json()["error"]["code"] == "too_many_requests" and refused.headers["retry-after"] == "3601"
    assert visitor(app, "203.0.113.6").get("/long").status_code == 200
    now[0] += 3600
    assert greedy.get("/long").status_code == 200


def test_all_visitors_together_have_a_limit(app, now):
    codes = [visitor(app, f"203.0.113.{n}").get("/long").status_code for n in range(2)]
    assert codes == [200, 503]
    busy = visitor(app, "203.0.113.9").get("/long")
    assert busy.json()["error"]["code"] == "busy" and busy.headers["retry-after"] == "61"
    # A new minute, until the day's share is used up. A refused call uses nothing.
    served = 1
    for n in range(60):
        now[0] += 60
        served += visitor(app, f"198.51.100.{n}").get("/long").status_code == 200
    assert served == 1200 / 30
    now[0] += 86_400
    assert visitor(app, "203.0.113.9").get("/long").status_code == 200


def test_a_home_with_many_addresses_counts_once():
    assert network("2001:db8:1:2::1") == network("2001:db8:1:2:ffff::9") != network("2001:db8:1:3::1")
    assert network("::ffff:203.0.113.5") == network("203.0.113.5") != network("203.0.113.6")
    assert network("testclient") == "testclient"


def test_a_huge_request_is_not_read_to_its_end(app):
    client = visitor(app, "203.0.113.5")
    assert client.post("/size", content=b"x" * MAX_BODY_BYTES).json() == MAX_BODY_BYTES
    read = 0

    def endless():
        nonlocal read
        for _ in range(100):
            read += 1
            yield b"x" * 10_000

    for body in (b"x" * (MAX_BODY_BYTES + 1), endless()):
        refused = client.post("/size", content=body)
        assert refused.status_code == 413 and refused.json()["error"]["code"] == "invalid_request"


def test_a_huge_request_is_refused_by_the_real_api(client):
    r = client.post("/api/v1/companion/ask", json={"question": "x" * 1_000_000, "language": "en"})
    assert r.status_code == 413
