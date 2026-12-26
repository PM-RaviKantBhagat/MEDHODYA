from dataclasses import replace
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends
from medhodya_engine import InvalidBirth, calculate
from medhodya_engine.career import Career
from pydantic import BaseModel, ConfigDict

from medhodya.limits import Limit
from medhodya.routes.charts import Birth, Chart, explain, read
from medhodya.rules import shown

router = APIRouter(tags=["career"])
YEAR = timedelta(days=365.25)
RULES = "brihat-jataka.work"


class WorkSource(BaseModel):
    """A planet the rule points to. certain is false when a rough birth time leaves it open."""

    model_config = ConfigDict(from_attributes=True)
    kind: str
    counted_from: str
    planet: str
    standing: str
    sun_exalted: bool
    certain: bool


class Work(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    rules_version: str
    sources: list[WorkSource]
    many_ways: bool


class ForecastPeriod(BaseModel):
    level: str
    lord: str
    start: datetime
    end: datetime


class CareerHorizon(BaseModel):
    """Calculated dates only. They say nothing about what will happen."""

    years: int
    periods: list[ForecastPeriod]


class CareerReport(BaseModel):
    chart: Chart
    work: Work | None  # None without a birth time, and until a Jyotishi approves the rules
    work_withheld: bool
    forecasts: list[CareerHorizon]


def _horizon(chart: Chart, years: int, now: datetime) -> CareerHorizon:
    end = now + years * YEAR
    found = []
    for maha in chart.dasha.periods if chart.dasha else []:
        for level, periods in (("Mahadasha", [maha]), ("Antardasha", maha.periods)):
            found += [
                ForecastPeriod(level=level, lord=p.lord, start=p.start, end=p.end)
                for p in periods
                if p.start < end and p.end > now
            ]
    return CareerHorizon(years=years, periods=found)


def _work(found: Career | None) -> Work | None:
    """Brihat Jataka chapter 10. Each part is given only when its own rule is approved."""
    if found is None:
        return None
    standing = shown(f"{RULES}.standing")
    sources = [
        s if standing else replace(s, standing="neutral", sun_exalted=False)
        for s in found.sources
        if shown(f"{RULES}.{s.kind}")
    ]
    many_ways = found.many_ways and shown(f"{RULES}.many-ways")
    if not sources and not many_ways:
        return None
    return Work.model_validate(replace(found, sources=tuple(sources), many_ways=many_ways))


@router.post("/career-analysis", dependencies=[Depends(Limit(30, work=0.1))])
def career_analysis(birth: Birth) -> CareerReport:
    try:
        calculated = calculate(read(birth))
    except InvalidBirth as problem:
        raise explain(problem) from None
    chart = Chart.model_validate(calculated)
    now = datetime.now(UTC)
    work = _work(calculated.career)
    return CareerReport(
        chart=chart,
        work=work,
        work_withheld=calculated.career is not None and work is None,
        forecasts=[_horizon(chart, years, now) for years in (5, 10)] if chart.dasha else [],
    )
