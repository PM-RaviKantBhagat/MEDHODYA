"""Checks that need no database."""

import json
import os
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[2]


@pytest.mark.parametrize("language", ["hi", "en"])
def test_every_error_has_a_translation(language):
    from medhodya.errors import ErrorCode

    messages = json.loads((ROOT / f"apps/web/messages/{language}.json").read_text("utf-8"))
    assert set(ErrorCode) <= set(messages["errors"])


def test_openapi_file_is_current():
    os.environ.setdefault("MEDHODYA_DATABASE_URL", "unused")
    os.environ.setdefault("MEDHODYA_SUPABASE_URL", "http://unused")
    from medhodya.main import create_app

    saved = json.loads((ROOT / "docs/openapi.json").read_text("utf-8"))
    assert saved == create_app().openapi(), "run: npm run openapi"


def test_notice_version_matches_the_pages_people_read():
    from medhodya.services.account import NOTICE_VERSION

    page = (ROOT / "apps/web/src/components/legal-page.tsx").read_text("utf-8")
    assert f'"{NOTICE_VERSION}"' in page


def test_a_test_site_needs_no_database_and_has_no_accounts(monkeypatch):
    from fastapi.testclient import TestClient
    from medhodya.config import Settings, get_settings
    from medhodya.main import create_app

    for name in ("MEDHODYA_DATABASE_URL", "MEDHODYA_SUPABASE_URL"):
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(ValueError, match="required"):
        Settings()
    monkeypatch.setenv("MEDHODYA_TEST_SITE", "true")
    get_settings.cache_clear()
    try:
        with TestClient(create_app()) as client:
            assert client.get("/api/v1/health").json()["database"] == "not_used"
            assert client.get("/api/v1/me").status_code == 404
            assert (
                client.get("/api/v1/review/rules").status_code == 404
            )  # it quotes rules nobody has approved
            assert client.post("/api/v1/places/search", json={"query": "Pune"}).json()[0]["name"] == "Pune"
        monkeypatch.setenv("MEDHODYA_REVIEW_DESK", "true")
        get_settings.cache_clear()
        with TestClient(create_app()) as client:
            assert client.get("/api/v1/review/rules").status_code == 200
    finally:
        monkeypatch.undo()
        get_settings.cache_clear()
