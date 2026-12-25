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
