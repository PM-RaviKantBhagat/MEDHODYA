import logging
import traceback
from enum import StrEnum
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

log = logging.getLogger("medhodya.errors")


class ErrorCode(StrEnum):
    """Every code has a translation at errors.<code> in the web dictionaries; a test checks this."""

    not_signed_in = "not_signed_in"
    account_not_found = "account_not_found"
    recent_sign_in_required = "recent_sign_in_required"
    notice_outdated = "notice_outdated"
    invalid_request = "invalid_request"
    birth_invalid = "birth_invalid"
    birth_in_future = "birth_in_future"
    date_out_of_range = "date_out_of_range"
    time_skipped = "time_skipped"
    polar_latitude = "polar_latitude"
    no_sunrise = "no_sunrise"
    too_many_requests = "too_many_requests"
    busy = "busy"
    not_found = "not_found"
    method_not_allowed = "method_not_allowed"
    service_unavailable = "service_unavailable"
    internal_error = "internal_error"


class ApiError(Exception):
    def __init__(self, status: int, code: ErrorCode, details: dict[str, Any] | None = None) -> None:
        super().__init__(code)
        self.status, self.code, self.details = status, code, details or {}


def error_response(
    request: Request, status: int, code: ErrorCode, details: dict[str, Any] | None = None
) -> JSONResponse:
    body = {
        "error": {"code": code, "message_key": f"errors.{code}", "details": details or {}},
        "request_id": getattr(request.state, "request_id", None),
    }
    return JSONResponse(body, status_code=status)


def safe_trace(exc: BaseException) -> list[str]:
    """File and line only. Exception messages can quote user data, so they are never logged."""
    return [f"{f.filename}:{f.lineno} {f.name}" for f in traceback.extract_tb(exc.__traceback__)[-6:]]


def install(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    def api_error(request: Request, exc: ApiError) -> JSONResponse:
        response = error_response(request, exc.status, exc.code, exc.details)
        if "retry_after" in exc.details:
            response.headers["Retry-After"] = str(exc.details["retry_after"])
        return response

    @app.exception_handler(RequestValidationError)
    def invalid(request: Request, exc: RequestValidationError) -> JSONResponse:
        # Say which field and rule failed, never the value that was sent.
        fields = [{"field": ".".join(map(str, e["loc"])), "rule": e["type"]} for e in exc.errors()]
        return error_response(request, 422, ErrorCode.invalid_request, {"fields": fields})

    @app.exception_handler(HTTPException)
    def http_error(request: Request, exc: HTTPException) -> JSONResponse:
        codes = {404: ErrorCode.not_found, 405: ErrorCode.method_not_allowed}
        return error_response(request, exc.status_code, codes.get(exc.status_code, ErrorCode.invalid_request))
