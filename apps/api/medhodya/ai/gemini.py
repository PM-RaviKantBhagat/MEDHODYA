"""Google's Gemini API, on its free tier. The only outside service the Companion can use, and it is optional.

On the free tier Google may keep what is sent and people may read it, so callers must send nothing personal:
see guard.py. Neither the question nor the answer is logged. https://ai.google.dev/gemini-api/terms
"""

import json
import logging
import threading
import time
from collections.abc import Iterator
from datetime import UTC, date, datetime

import httpx

from medhodya.config import get_settings

log = logging.getLogger("medhodya.ai")
ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models"
TIMEOUT = httpx.Timeout(30, connect=5)
REST = 60  # seconds to leave a model alone after it says that its limit is reached
_lock = threading.Lock()
_resting: dict[str, float] = {}
_used: dict[date, int] = {}


class Unavailable(Exception):
    """No key, no quota, or no usable answer. The caller answers from the books instead."""


def ready() -> bool:
    settings = get_settings()
    return settings.gemini_api_key is not None and bool(settings.gemini_api_key.get_secret_value())


def _count() -> None:
    today = datetime.now(UTC).date()
    with _lock:
        used = _used.get(today, 0)
        if used >= get_settings().ai_daily_limit:
            raise Unavailable("daily limit")
        _used.clear()
        _used[today] = used + 1


def _open_models() -> list[str]:
    now = time.monotonic()
    names = [m.strip() for m in get_settings().gemini_models.split(",") if m.strip()]
    return [m for m in names if _resting.get(m, 0) <= now]


def _lines(response: httpx.Response) -> Iterator[str]:
    """The text in each event, until the model stops. A stop for any other reason is not an answer."""
    ended = None
    for line in response.iter_lines():
        if not line.startswith("data:"):
            continue
        for candidate in json.loads(line[5:]).get("candidates", [])[:1]:
            for part in candidate.get("content", {}).get("parts", []):
                if part.get("text") and not part.get("thought"):
                    yield part["text"]
            ended = candidate.get("finishReason", ended)
    if ended != "STOP":
        raise Unavailable(f"ended with {ended}")


def stream(instructions: str, prompt: str) -> Iterator[str]:
    """Pieces of the answer as they come. Raises Unavailable, also part of the way through."""
    key = get_settings().gemini_api_key
    if not ready() or key is None:
        raise Unavailable("no key")
    _count()
    body = {
        "system_instruction": {"parts": [{"text": instructions}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"maxOutputTokens": 2000, "thinkingConfig": {"thinkingLevel": "low"}},
    }
    for model in _open_models():
        try:
            with httpx.stream(
                "POST",
                f"{ENDPOINT}/{model}:streamGenerateContent",
                params={"alt": "sse"},
                headers={"x-goog-api-key": key.get_secret_value()},
                json=body,
                timeout=TIMEOUT,
            ) as response:
                if response.status_code == 200:
                    yield from _lines(response)
                    return
                # Only the number: Google's message can repeat what was sent.
                log.warning("gemini", extra={"fields": {"model": model, "status": response.status_code}})
                if response.status_code in (429, 503):
                    _resting[model] = time.monotonic() + REST
        except (httpx.HTTPError, ValueError) as problem:
            log.warning("gemini", extra={"fields": {"model": model, "error_type": type(problem).__name__}})
            raise Unavailable("connection") from None
    raise Unavailable("no model answered")
