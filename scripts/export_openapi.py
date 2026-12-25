"""Writes docs/openapi.json from the API code. Run with: npm run openapi"""

import json
import os
from pathlib import Path

os.environ.setdefault("MEDHODYA_DATABASE_URL", "unused")
os.environ.setdefault("MEDHODYA_SUPABASE_URL", "http://unused")
from medhodya.main import create_app  # noqa: E402

target = Path(__file__).parent.parent / "docs/openapi.json"
target.write_text(json.dumps(create_app().openapi(), indent=2, ensure_ascii=False) + "\n", "utf-8")
