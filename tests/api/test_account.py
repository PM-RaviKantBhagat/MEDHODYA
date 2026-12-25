import base64
import json
import time

import httpx
import jwt
import pytest
from conftest import sign_in
from cryptography.hazmat.primitives.asymmetric import ec
from medhodya import auth
from medhodya.services.account import NOTICE_VERSION
from seed import remove_library, seed_library, seed_user

ME = "/api/v1/me"
CONSENT = {"granted": True, "notice_version": NOTICE_VERSION, "notice_language": "hi"}
REQUIRED = ["terms", "adult_declaration"]


def code(response) -> str:
    return response.json()["error"]["code"]


def test_health_is_public(client):
    r = client.get("/api/v1/health")
    assert r.status_code == 200 and r.json()["database"] == "reachable"


PUBLIC = {
    ("get", "/api/v1/health"),
    ("post", "/api/v1/places/search"),
    ("post", "/api/v1/charts/calculate"),
    ("post", "/api/v1/panchang"),
    ("post", "/api/v1/matching"),
    ("post", "/api/v1/muhurat"),
    ("post", "/api/v1/career-analysis"),
    ("post", "/api/v1/life-journey"),
    ("post", "/api/v1/readings"),
    ("get", "/api/v1/library/books"),
    ("post", "/api/v1/library/search"),
    ("get", "/api/v1/companion/questions"),
    ("post", "/api/v1/companion/ask"),
    ("post", "/api/v1/companion/chat"),
    ("get", "/api/v1/companion/abilities"),
    ("post", "/api/v1/companion/feedback"),
    ("post", "/api/v1/reports"),
    ("get", "/api/v1/review/rules"),
    ("get", "/api/v1/review/pages"),
    ("post", "/api/v1/review/try"),
}


def endpoints(client) -> list[tuple[str, str]]:
    found = {(m, p) for p, ops in client.app.openapi()["paths"].items() for m in ops}
    return sorted(found - PUBLIC)


def test_every_other_endpoint_needs_a_token(client):
    found = endpoints(client)
    assert len(found) == 6
    for method, path in found:
        r = client.request(method, path)
        assert (r.status_code, code(r)) == (401, "not_signed_in"), (method, path)


def test_new_account_defaults(client, make_account):
    hindi, english = make_account("hi"), make_account("en")
    me = client.get(ME, headers=hindi.headers).json()
    assert me["id"] == hindi.id and me["email"] == hindi.email
    assert me["preferred_language"] == "hi" and me["consents_needed"] == REQUIRED
    assert client.get(ME, headers=english.headers).json()["preferred_language"] == "en"


def test_two_users_on_every_endpoint(client, two, admin_db):
    a, b = two
    library = seed_library(admin_db)
    ids_b = seed_user(admin_db, b.id, library)
    seed_user(admin_db, a.id, library)
    secrets_of_b = [b.id, b.email, *(ids_b[k] for k in ("birth", "run", "run2", "report", "chat", "message"))]
    before = client.get(f"{ME}/export", headers=b.headers).json()["data"]
    calls = {
        ("get", ME): {},
        ("patch", ME): {"json": {"display_name": "A", "preferred_language": "en"}},
        ("get", f"{ME}/consents"): {},
        ("post", f"{ME}/consents"): {"json": {"purposes": REQUIRED, **CONSENT}},
        ("get", f"{ME}/export"): {},
        ("delete", ME): {},  # last
    }
    assert sorted(calls) == endpoints(client), "add new endpoints to this test"
    for (method, path), kwargs in calls.items():
        r = client.request(method, path, headers=a.headers, **kwargs)
        assert r.status_code < 300, (method, path, r.text)
        assert not [s for s in secrets_of_b if s in r.text], (method, path)
    assert client.get(f"{ME}/export", headers=b.headers).json()["data"] == before
    admin_db.execute("delete from auth.users where id = %s", (b.id,))
    remove_library(admin_db, library)


def test_change_settings(client, make_account):
    a = make_account()
    r = client.patch(ME, headers=a.headers, json={"display_name": "  रवि  "})
    assert r.json()["display_name"] == "रवि" and r.json()["preferred_language"] == "hi"
    r = client.patch(ME, headers=a.headers, json={"preferred_language": "en"})
    assert r.json()["display_name"] == "रवि" and r.json()["preferred_language"] == "en"
    assert client.patch(ME, headers=a.headers, json={"display_name": " "}).json()["display_name"] is None


@pytest.mark.parametrize(
    "body",
    [
        {"id": "x"},
        {"preferred_language": "fr"},
        {"preferred_language": None},
        {"display_name": "private-value" * 9},
    ],
)
def test_bad_settings_are_refused_without_echoing_them(client, make_account, body):
    r = client.patch(ME, headers=make_account().headers, json=body)
    assert (r.status_code, code(r)) == (422, "invalid_request")
    assert "private-value" not in r.text


def test_consents_are_append_only_and_versioned(client, make_account):
    h = make_account().headers
    assert (
        client.post(f"{ME}/consents", headers=h, json={"purposes": REQUIRED, **CONSENT}).json()["needed"]
        == []
    )
    assert client.get(ME, headers=h).json()["consents_needed"] == []
    withdrawn = client.post(
        f"{ME}/consents", headers=h, json={"purposes": ["terms"], **CONSENT, "granted": False}
    )
    assert withdrawn.json()["needed"] == ["terms"] and len(withdrawn.json()["history"]) == 3
    old = client.post(
        f"{ME}/consents", headers=h, json={"purposes": ["terms"], **CONSENT, "notice_version": "0"}
    )
    assert (old.status_code, code(old)) == (409, "notice_outdated")


def test_delete_leaves_nothing(client, make_account, admin_db, stack):
    a, b = make_account(), make_account()
    library = seed_library(admin_db)
    seed_user(admin_db, a.id, library)
    seed_user(admin_db, b.id, library)
    assert client.delete(ME, headers=a.headers).status_code == 204
    columns = admin_db.execute(
        "select format('%I.%I', table_schema, table_name) t, column_name c from information_schema.columns"
        " join information_schema.tables using (table_schema, table_name) where table_type = 'BASE TABLE'"
        " and table_schema in ('public', 'private', 'auth')"
    ).fetchall()
    assert len(columns) > 200
    for table in {r["t"] for r in columns}:
        left = admin_db.execute(
            f"select count(*) n from {table} t where to_jsonb(t)::text like any(%s)",
            ([f"%{a.id}%", f"%{a.email}%"],),
        ).fetchone()["n"]
        assert left == 0, f"{table} still mentions the deleted user"
    # The token is still inside its lifetime, but the account is gone and must not come back.
    for call in (client.get(ME, headers=a.headers), client.delete(ME, headers=a.headers)):
        assert (call.status_code, code(call)) == (401, "account_not_found")
    with pytest.raises(httpx.HTTPStatusError):
        sign_in(stack, a.email)
    assert len(client.get(f"{ME}/export", headers=b.headers).json()["data"]["birth_profiles"]) == 1
    admin_db.execute("delete from auth.users where id = %s", (b.id,))
    remove_library(admin_db, library)


def test_delete_needs_a_recent_sign_in(client, make_account, monkeypatch):
    a = make_account()
    later = time.time() + auth.RECENT_SIGN_IN_SECONDS + 5
    monkeypatch.setattr(auth.time, "time", lambda: later)
    r = client.delete(ME, headers=a.headers)
    assert (r.status_code, code(r)) == (403, "recent_sign_in_required")
    assert client.get(ME, headers=a.headers).status_code == 200


def test_forged_tokens_are_refused(client, make_account, stack):
    a = make_account()
    real = jwt.decode(a.token, options={"verify_signature": False})
    header = jwt.get_unverified_header(a.token)
    assert header["alg"] == "ES256"
    other_key = ec.generate_private_key(ec.SECP256R1())
    part = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).rstrip(b"=").decode()  # noqa: E731
    head, _, sig = a.token.split(".")
    forged = {
        "another key": jwt.encode(real, other_key, "ES256", headers={"kid": header["kid"]}),
        "shared secret": jwt.encode(real, stack["JWT_SECRET"], "HS256", headers={"kid": header["kid"]}),
        "no signature": f"{part({'alg': 'none', 'kid': header['kid']})}.{part(real)}.",
        "edited claims": f"{head}.{part({**real, 'sub': '00000000-0000-0000-0000-000000000000'})}.{sig}",
        "publishable key": stack["ANON_KEY"],
        "service key": stack["SERVICE_ROLE_KEY"],
        "nonsense": "x",
    }
    for name, token in forged.items():
        r = client.get(ME, headers={"Authorization": f"Bearer {token}"})
        assert (r.status_code, code(r)) == (401, "not_signed_in"), name


def test_token_from_another_issuer_is_refused(client, make_account, monkeypatch):
    a = make_account()
    monkeypatch.setattr(auth, "get_settings", lambda: type("S", (), {"issuer": "http://elsewhere/auth/v1"}))
    assert client.get(ME, headers=a.headers).status_code == 401  # right key, wrong issuer


def test_logs_hold_no_personal_data(client, make_account, caplog):
    a = make_account()
    with caplog.at_level("INFO"):
        client.get(f"{ME}?note=private-value", headers=a.headers)
        client.patch(ME, headers=a.headers, json={"display_name": "private-value"})
        client.get(f"/api/v1/none/{a.id}", headers=a.headers)
    entries = [r for r in caplog.records if r.name == "medhodya.requests"]
    assert [r.fields["route"] for r in entries][-1] == "unmatched" and len(entries) == 3
    dumped = str([r.__dict__ for r in caplog.records if r.name.startswith("medhodya")])
    for private in (a.id, a.email, a.token, "private-value"):
        assert private not in dumped


def test_unexpected_errors_reveal_nothing(client, make_account, monkeypatch, caplog):
    def fail(_):
        raise RuntimeError("private-value")

    monkeypatch.setattr("medhodya.services.account.get_me", fail)
    r = client.get(ME, headers={**make_account().headers, "Origin": "http://127.0.0.1:3000"})
    assert (r.status_code, code(r)) == (500, "internal_error")
    assert "private-value" not in r.text and "private-value" not in caplog.text
    assert r.headers["access-control-allow-origin"] == "http://127.0.0.1:3000"


def test_only_our_web_app_may_call_from_a_browser(client):
    ask = {"Access-Control-Request-Method": "GET"}
    ours = client.options(ME, headers={"Origin": "http://127.0.0.1:3000", **ask})
    other = client.options(ME, headers={"Origin": "https://example.com", **ask})
    assert (
        "access-control-allow-origin" in ours.headers and "access-control-allow-origin" not in other.headers
    )
