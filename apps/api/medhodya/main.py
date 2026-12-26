from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from medhodya import db, errors, logs
from medhodya.config import get_settings
from medhodya.limits import BodyLimit
from medhodya.routes import (
    career,
    charts,
    companion,
    health,
    library,
    life_journey,
    matching,
    me,
    muhurat,
    panchang,
    places,
    readings,
    reports,
    review,
)
from medhodya.version import VERSION


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    logs.configure()
    if get_settings().test_site:
        yield
        return
    db.pool().open(wait=False)  # the API starts, and reports "degraded", even if the database is down
    yield
    db.pool().close()


def create_app() -> FastAPI:
    # Interactive docs are off: the contract is docs/openapi.json.
    app = FastAPI(
        title="MEDHODYA API",
        version=VERSION,
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    for router in (
        health.router,
        me.router,
        places.router,
        charts.router,
        career.router,
        life_journey.router,
        readings.router,
        reports.router,
        review.router,
        panchang.router,
        matching.router,
        muhurat.router,
        library.router,
        companion.router,
    ):
        if router is me.router and get_settings().test_site:
            continue
        if router is review.router and not get_settings().desk_open:
            continue
        app.include_router(router, prefix="/api/v1")
    errors.install(app)
    app.add_middleware(BodyLimit)
    logs.install(app)
    app.add_middleware(GZipMiddleware, minimum_size=2000)  # a chart holds hundreds of Dasha periods
    app.add_middleware(
        CORSMiddleware,
        allow_origins=get_settings().allowed_origins,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
        expose_headers=["X-Request-ID"],
    )
    return app
