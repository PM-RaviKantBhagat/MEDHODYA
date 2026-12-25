from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends
from medhodya_engine import InvalidBirth, calculate
from pydantic import BaseModel, ConfigDict

from medhodya.limits import Limit
from medhodya.routes.charts import Birth, Chart, explain, read

router = APIRouter(tags=["career"])
YEAR = timedelta(days=365.25)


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
    work: Work | None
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


@router.post("/career-analysis", dependencies=[Depends(Limit(30))])
def career_analysis(birth: Birth) -> CareerReport:
    try:
        calculated = calculate(read(birth))
    except InvalidBirth as problem:
        raise explain(problem) from None
    chart = Chart.model_validate(calculated)
    now = datetime.now(UTC)
    return CareerReport(
        chart=chart,
        work=Work.model_validate(calculated.career) if calculated.career else None,
        forecasts=[_horizon(chart, years, now) for years in (5, 10)] if chart.dasha else [],
    )
