from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import APIRouter, Depends
from medhodya_engine import InvalidBirth, calculate
from pydantic import BaseModel, ConfigDict

from medhodya.limits import Limit
from medhodya.routes.charts import Birth, Chart, explain, read

router = APIRouter(tags=["career"])


class ForecastPeriod(BaseModel):
    level: str
    lord: str
    start: datetime
    end: datetime
    explanation: str


class CareerHorizon(BaseModel):
    years: int
    starts_at: datetime
    ends_at: datetime
    periods: list[ForecastPeriod]
    status: str
    explanation: str


class CareerReport(BaseModel):
    """A chart-grounded career report. No unreviewed Jyotish interpretation is generated."""

    model_config = ConfigDict(extra="forbid")
    report_version: str
    generated_at: datetime
    chart: Chart
    chart_observations: list[dict[str, Any]]
    forecasts: list[CareerHorizon]
    interpretation_status: str
    interpretation_message: str
    limitations: list[str]


@router.post("/career-analysis", dependencies=[Depends(Limit(30))])
def career_analysis(birth: Birth) -> CareerReport:
    try:
        chart = Chart.model_validate(calculate(read(birth)))
    except InvalidBirth as problem:
        raise explain(problem) from None

    observations: list[dict[str, Any]] = []
    if chart.ascendant is not None:
        observations.append(
            {
                "key": "ascendant",
                "label": "D1 ascendant",
                "sign": chart.ascendant.sign,
                "house": None,
                "time_sensitive": bool(chart.ascendant.varies),
                "varies": chart.ascendant.varies,
            }
        )
    for name, position in chart.planets.items():
        observations.append(
            {
                "key": name,
                "label": name.title(),
                "d1_sign": position.sign,
                "d1_house": position.house,
                "d9_sign": position.d9,
                "d10_sign": position.d10,
                "retrograde": position.retrograde,
                "time_sensitive": bool(position.varies),
                "varies": position.varies,
            }
        )

    now = datetime.now(UTC)
    forecasts: list[CareerHorizon] = []
    if chart.dasha is not None:

        def collect(periods: Any, level: str, start: datetime, end: datetime) -> list[ForecastPeriod]:
            result: list[ForecastPeriod] = []
            for period in periods:
                if period.end <= start or period.start >= end:
                    continue
                result.append(
                    ForecastPeriod(
                        level=level,
                        lord=period.lord,
                        start=period.start,
                        end=period.end,
                        explanation=(
                            "Calculated Vimshottari period dates only; this does "
                            "not establish a career event or outcome."
                        ),
                    )
                )
                if period.periods:
                    child_level = "Antardasha" if level == "Mahadasha" else "Pratyantardasha"
                    result.extend(collect(period.periods, child_level, start, end))
            return result

        for years in (5, 10):
            horizon_end = now + timedelta(days=365.2425 * years)
            forecasts.append(
                CareerHorizon(
                    years=years,
                    starts_at=now,
                    ends_at=horizon_end,
                    periods=collect(chart.dasha.periods, "Mahadasha", now, horizon_end),
                    status="timing_only_pending_expert_review",
                    explanation=(
                        "Calculated Vimshottari periods within this horizon. Personalized career "
                        "meanings await sourced rules and Jyotish expert approval."
                    ),
                )
            )

    limitations = [
        "These are calculated chart observations, not career predictions.",
        (
            "Five- and ten-year views currently show calculated Dasha "
            "timing only, not personalized career predictions."
        ),
        (
            "No career interpretation rule in the current source "
            "register has been approved by a Jyotish reviewer."
        ),
        (
            "No career score, guaranteed outcome, job timing, salary "
            "estimate, or prescribed career choice is generated."
        ),
        "Astrological predictive claims are not scientifically established.",
    ]
    if not chart.has_birth_time:
        limitations.append(
            "Birth time is unknown: ascendant, houses, D10 ascendant "
            "and exact Vimshottari Dasha are unavailable."
        )
    elif birth.accuracy == "approximate":
        limitations.append(
            "Birth time is approximate. Review the varies fields and chart "
            "warnings before relying on time-sensitive factors."
        )

    return CareerReport(
        report_version="career-2026.1",
        generated_at=datetime.now(UTC),
        chart=chart,
        chart_observations=observations,
        forecasts=forecasts,
        interpretation_status="pending_expert_review",
        interpretation_message=(
            "Chart calculations are available. Traditional career interpretations will appear only "
            "after their source passages and rules have been reviewed and approved."
        ),
        limitations=limitations,
    )
