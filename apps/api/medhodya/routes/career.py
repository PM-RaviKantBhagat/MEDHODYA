from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends
from medhodya_engine import InvalidBirth, calculate
from pydantic import BaseModel, ConfigDict

from medhodya.limits import Limit
from medhodya.routes.charts import Birth, Chart, explain, read

router = APIRouter(tags=["career"])


class CareerReport(BaseModel):
    """A chart-grounded career report. No unreviewed Jyotish interpretation is generated."""

    model_config = ConfigDict(extra="forbid")
    report_version: str
    generated_at: datetime
    chart: Chart
    chart_observations: list[dict[str, Any]]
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
        observations.append({
            "key": "ascendant",
            "label": "D1 ascendant",
            "sign": chart.ascendant.sign,
            "house": None,
            "time_sensitive": bool(chart.ascendant.varies),
            "varies": chart.ascendant.varies,
        })
    for name, position in chart.planets.items():
        observations.append({
            "key": name,
            "label": name.title(),
            "d1_sign": position.sign,
            "d1_house": position.house,
            "d9_sign": position.d9,
            "d10_sign": position.d10,
            "retrograde": position.retrograde,
            "time_sensitive": bool(position.varies),
            "varies": position.varies,
        })

    limitations = [
        "These are calculated chart observations, not career predictions.",
        "No career interpretation rule in the current source register has been approved by a Jyotish reviewer.",
        "No career score, guaranteed outcome, job timing, salary estimate, or prescribed career choice is generated.",
        "Astrological predictive claims are not scientifically established.",
    ]
    if not chart.has_birth_time:
        limitations.append(
            "Birth time is unknown: ascendant, houses, D10 ascendant and exact Vimshottari Dasha are unavailable."
        )
    elif birth.accuracy == "approximate":
        limitations.append(
            "Birth time is approximate. Review the varies fields and chart warnings before relying on time-sensitive factors."
        )

    return CareerReport(
        report_version="career-2026.1",
        generated_at=datetime.now(UTC),
        chart=chart,
        chart_observations=observations,
        interpretation_status="pending_expert_review",
        interpretation_message=(
            "Chart calculations are available. Traditional career interpretations will appear only "
            "after their source passages and rules have been reviewed and approved."
        ),
        limitations=limitations,
    )
