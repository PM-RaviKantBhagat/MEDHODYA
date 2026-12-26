"""Life Journey: past and coming Vimshottari periods from MEDHODYA's own engine.

Nothing is sent to another service. No event is interpreted until source-linked rules are approved.
"""

from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends
from medhodya_engine import InvalidBirth, calculate
from pydantic import BaseModel, ConfigDict

from medhodya.limits import Limit
from medhodya.routes.charts import Birth, Chart, Dasha, explain, read

router = APIRouter(tags=["life-journey"])


class Period(BaseModel):
    lord: str
    start: datetime
    end: datetime
    level: str = "Mahadasha"


class Timeline(BaseModel):
    years: int
    direction: str
    start: datetime
    end: datetime
    periods: list[Period]
    interpretation_status: str = "pending_expert_review"


class CategoryStatus(BaseModel):
    category: str
    interpretation_status: str
    message: str


class LifeJourneyReport(BaseModel):
    model_config = ConfigDict(extra="forbid")
    report_version: str
    generated_at: datetime
    provider: str
    provider_engine: str | None
    provider_year_mode: str | None
    convention: dict[str, str]
    timelines: list[Timeline]
    categories: list[CategoryStatus]
    evidence: list[dict[str, str]]
    review_status: str
    limitations: list[str]


PAST = 15
YEAR = timedelta(days=365.25)


def _timeline(dasha: Dasha, years: int, start: datetime, end: datetime) -> Timeline:
    return Timeline(
        years=years,
        direction="past" if years == PAST else "future",
        start=start,
        end=end,
        periods=[
            Period(lord=p.lord, start=p.start, end=p.end)
            for p in dasha.periods
            if p.start < end and p.end > start
        ],
    )


def _timelines(dasha: Dasha, now: datetime) -> list[Timeline]:
    past = _timeline(dasha, PAST, now - PAST * YEAR, now)
    return [past, *(_timeline(dasha, years, now, now + years * YEAR) for years in (1, 5, 10))]


@router.post("/life-journey", dependencies=[Depends(Limit(30, work=0.1))])
def life_journey(birth: Birth) -> LifeJourneyReport:
    try:
        chart = Chart.model_validate(calculate(read(birth)))
    except InvalidBirth as problem:
        raise explain(problem) from None
    now = datetime.now(UTC)
    limitations = [
        "These are calculated planetary periods. They do not show that an event happened or will happen.",
        (
            "Personal, family and career readings are withheld until "
            "each rule has a checked source and a reviewer."
        ),
        "Astrological predictions are traditional interpretations and are not scientifically established.",
    ]
    if birth.accuracy == "approximate" and chart.dasha is not None:
        limitations.append(
            f"The birth time is approximate, so dates can move by up to {chart.dasha.shift_days:.0f} days."
        )
    return LifeJourneyReport(
        report_version="life-journey-2026.2",
        generated_at=now,
        provider="MEDHODYA",
        provider_engine=chart.engine_version,
        provider_year_mode=str(chart.dasha.year_days) if chart.dasha else None,
        convention={"version": chart.convention_version},
        timelines=_timelines(chart.dasha, now) if chart.dasha else [],
        categories=[
            CategoryStatus(
                category=category,
                interpretation_status="pending_expert_review",
                message="A personal reading appears only after its rules are sourced and reviewed.",
            )
            for category in ("personal", "family", "career")
        ],
        evidence=[
            {
                "type": "calculation",
                "source": "MEDHODYA",
                "reference": chart.engine_version,
                "detail": "Vimshottari Mahadasha periods calculated from the Moon's position at birth.",
            }
        ],
        review_status="pending_expert_review",
        limitations=limitations,
    )
