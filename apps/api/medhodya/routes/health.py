import logging
from typing import Literal

from fastapi import APIRouter, Response
from pydantic import BaseModel

from medhodya import db
from medhodya.config import get_settings
from medhodya.version import VERSION

router = APIRouter(tags=["health"])
log = logging.getLogger("medhodya.health")


class Health(BaseModel):
    status: Literal["ok", "degraded"]
    version: str
    database: Literal["reachable", "unreachable", "not_used"]


@router.get("/health", responses={503: {"model": Health}})
def health(response: Response) -> Health:
    if get_settings().test_site:
        return Health(status="ok", version=VERSION, database="not_used")
    try:
        with db.pool().connection(timeout=2) as conn:
            conn.execute("select 1")
    except Exception as exc:
        log.error("database unreachable", extra={"fields": {"error_type": type(exc).__name__}})
        response.status_code = 503
        return Health(status="degraded", version=VERSION, database="unreachable")
    return Health(status="ok", version=VERSION, database="reachable")


_COPY = __import__("uuid").uuid4().hex[:6]


@router.get("/probe")
def probe(request: __import__("fastapi").Request) -> dict[str, object]:
    """Temporary, behind sign-in: how the host passes on the caller's own address. Values are shortened."""
    import hashlib

    def short(v: str) -> list[str]:
        return [hashlib.sha256((_SALT + p.strip()).encode()).hexdigest()[:6] for p in v.split(",")]

    names = [n for n in request.headers if "for" in n or "ip" in n or "client" in n]
    return {
        "copy": _COPY,
        "client": short(request.client.host if request.client else ""),
        "port": bool(request.client and request.client.port),
        "headers": {n: [short(v) for v in request.headers.getlist(n)] for n in names},
        "allow": __import__("os").environ.get("FORWARDED_ALLOW_IPS"),
    }


_SALT = "probe"
