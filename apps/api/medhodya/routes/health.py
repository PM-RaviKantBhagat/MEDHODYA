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
