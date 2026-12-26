"""Tests run against a real local Supabase stack (npm run db:start). Accounts are made through Supabase Auth."""

import itertools
import json
import os
import subprocess
import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import httpx
import psycopg
import pytest
from fastapi.testclient import TestClient
from medhodya import rules
from psycopg.rows import dict_row

ROOT = Path(__file__).parent.parent
API_DATABASE_URL = "postgresql://medhodya_api:local-development-only@127.0.0.1:54322/postgres"
PASSWORD = "test-only-pass-phrase"


@dataclass
class Account:
    id: str
    email: str
    token: str

    @property
    def headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token}"}


@pytest.fixture(scope="session")
def clock() -> Iterator[int]:
    """Each look is a minute later than the last, across all files, so that no test meets another's limit."""
    return itertools.count(0, 61)


@pytest.fixture
def unreviewed(monkeypatch) -> None:
    """The rules as they were before any review, whatever the record in the repository says today."""
    monkeypatch.setattr(rules, "rules", lambda: dict(rules.candidates()))
    monkeypatch.setattr(rules, "reviewers", dict)
    monkeypatch.setattr(rules, "traditions", lambda: frozenset({"parashari"}))


@pytest.fixture(autouse=True)
def nobody_has_used_the_site() -> None:
    """The time shared by all endpoints starts afresh for each test."""
    from medhodya.limits import EVERYONE, ONE_ADDRESS

    for meter in (ONE_ADDRESS, *EVERYONE):
        meter.clear()


@pytest.fixture(scope="session")
def stack() -> dict[str, str]:
    cli = ROOT / "node_modules/.bin/supabase"
    out = subprocess.run([cli, "status", "-o", "json"], cwd=ROOT, capture_output=True, text=True)
    if out.returncode:
        pytest.exit("Local Supabase is not running. Start it with: npm run db:start", 2)
    status: dict[str, str] = json.loads(out.stdout)
    assert "127.0.0.1" in status["API_URL"], "tests create and delete accounts: local stack only"
    os.environ["MEDHODYA_DATABASE_URL"] = API_DATABASE_URL
    os.environ["MEDHODYA_SUPABASE_URL"] = status["API_URL"]
    os.environ["MEDHODYA_WEB_ORIGINS"] = "http://127.0.0.1:3000"
    return status


@pytest.fixture(scope="session")
def admin_db(stack: dict[str, str]) -> Iterator[psycopg.Connection]:
    with psycopg.connect(
        stack["DB_URL"], autocommit=True, row_factory=dict_row, cursor_factory=psycopg.ClientCursor
    ) as conn:
        yield conn


@pytest.fixture(scope="session")
def client(stack: dict[str, str]) -> Iterator[TestClient]:
    from medhodya.main import create_app

    with TestClient(create_app(), raise_server_exceptions=False) as c:
        yield c


def sign_in(stack: dict[str, str], email: str) -> str:
    r = httpx.post(
        f"{stack['API_URL']}/auth/v1/token?grant_type=password",
        headers={"apikey": stack["PUBLISHABLE_KEY"]},
        json={"email": email, "password": PASSWORD},
    )
    r.raise_for_status()
    token: str = r.json()["access_token"]
    return token


@pytest.fixture
def make_account(stack: dict[str, str], admin_db: psycopg.Connection) -> Iterator:
    made: list[str] = []

    def make(language: str = "hi") -> Account:
        email = f"test-{uuid.uuid4().hex[:12]}@example.com"
        r = httpx.post(
            f"{stack['API_URL']}/auth/v1/admin/users",
            headers={"apikey": stack["SECRET_KEY"], "Authorization": f"Bearer {stack['SECRET_KEY']}"},
            json={
                "email": email,
                "password": PASSWORD,
                "email_confirm": True,
                "user_metadata": {"language": language},
            },
        )
        r.raise_for_status()
        made.append(r.json()["id"])
        return Account(r.json()["id"], email, sign_in(stack, email))

    yield make
    admin_db.execute("delete from auth.users where id = any(%s::uuid[])", (made,))


@pytest.fixture
def two(make_account) -> tuple[Account, Account]:
    return make_account(), make_account()
