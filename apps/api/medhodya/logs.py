"""One JSON object per line. Paths are logged as route templates, without ids or query strings."""

import json
import logging
import sys
import time
import uuid
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime

from fastapi import FastAPI, Request, Response

from medhodya.errors import ErrorCode, error_response, safe_trace

log = logging.getLogger("medhodya.requests")


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "time": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "severity": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            **getattr(record, "fields", {}),
        }
        return json.dumps(entry, ensure_ascii=False)


def configure() -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    logging.basicConfig(level=logging.INFO, handlers=[handler], force=True)
    # uvicorn's own access log would print full URLs.
    logging.getLogger("uvicorn.access").disabled = True


def install(app: FastAPI) -> None:
    @app.middleware("http")
    async def log_request(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        request.state.request_id = str(uuid.uuid4())
        started = time.perf_counter()
        fields: dict[str, object] = {}
        try:
            response = await call_next(request)
        except Exception as exc:  # last resort: nothing about the cause reaches the caller
            fields = {"error_type": type(exc).__name__, "trace": safe_trace(exc)}
            response = error_response(request, 500, ErrorCode.internal_error)
        route = request.scope.get("route")
        level = logging.ERROR if response.status_code >= 500 else logging.INFO
        fields |= {
            "request_id": request.state.request_id,
            "method": request.method,
            "route": getattr(route, "path", "unmatched"),
            "status": response.status_code,
            "duration_ms": round((time.perf_counter() - started) * 1000, 1),
        }
        log.log(level, "request", extra={"fields": fields})
        response.headers["X-Request-ID"] = request.state.request_id
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response
