"""Source-gated Life Journey report using Navamsha for deterministic Vedic timing.

No personalized event interpretation is generated until source-linked rules are approved.
"""
import os
from datetime import UTC, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import httpx
from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict

from medhodya.errors import ApiError, ErrorCode
from medhodya.limits import Limit
from medhodya.routes.charts import Birth, read

router = APIRouter(tags=["life-journey"])
BASE_URL = "https://api.navamsha.in"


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


def _provider_birth(birth: Birth) -> dict[str, Any]:
    if birth.local_time is None:
        raise ValueError("A known birth time is required for Navamsha Dasha timelines.")
    local = datetime.combine(birth.birth_date, birth.local_time).replace(
        tzinfo=ZoneInfo(birth.timezone), fold=birth.fold or 0
    )
    offset = local.utcoffset()
    if offset is None:
        raise ValueError("Birth timezone offset could not be resolved.")
    return {
        "year": birth.birth_date.year,
        "month": birth.birth_date.month,
        "date": birth.birth_date.day,
        "hours": birth.local_time.hour,
        "minutes": birth.local_time.minute,
        "seconds": birth.local_time.second,
        "latitude": birth.latitude,
        "longitude": birth.longitude,
        "timezone": offset.total_seconds() / 3600,
        "settings": {"ayanamsha": "lahiri", "node_type": "mean", "observation_point": "topocentric"},
    }


def _request(path: str, payload: dict[str, Any]) -> dict[str, Any]:
    key = os.environ.get("NAVAMSHA_API_KEY")
    if not key:
        raise ApiError(503, ErrorCode.service_unavailable)
    try:
        response = httpx.post(
            f"{BASE_URL}{path}",
            headers={"X-API-Key": key, "Content-Type": "application/json"},
            json=payload,
            timeout=httpx.Timeout(15.0, connect=5.0),
        )
        response.raise_for_status()
        data = response.json()
        if data.get("statusCode", 200) >= 400 or not isinstance(data.get("output"), dict):
            raise ValueError("Unexpected provider response")
        return data["output"]
    except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError):
        # Never include request bodies or provider response text: they may contain birth data.
        raise ApiError(503, ErrorCode.service_unavailable) from None


def _periods(output: dict[str, Any], start: datetime, end: datetime) -> list[Period]:
    rows = output.get("mahadashas", [])
    result: list[Period] = []
    for row in rows:
        try:
            begins = datetime.fromisoformat(row["start"].replace("Z", "+00:00"))
            finishes = datetime.fromisoformat(row["end"].replace("Z", "+00:00"))
            if finishes <= start or begins >= end:
                continue
            result.append(Period(lord=str(row["lord"]), start=begins, end=finishes))
        except (KeyError, TypeError, ValueError):
            continue
    return result


@router.post("/life-journey", dependencies=[Depends(Limit(10))])
def life_journey(birth: Birth) -> LifeJourneyReport:
    try:
        # Validate the same birth input and timezone rules as MEDHODYA's own engine.
        read(birth)
        payload = _provider_birth(birth)
    except ValueError as problem:
        raise ApiError(422, ErrorCode.birth_invalid, {"reason": str(problem)}) from None

    kundali = _request("/api/v1/kundali/basic", payload)
    dasha = _request("/api/v1/dasha/vimshottari", payload)
    now = datetime.now(UTC)
    past_start = now - timedelta(days=365.2425 * 15)
    horizons = [
        Timeline(years=15, direction="past", start=past_start, end=now,
                 periods=_periods(dasha, past_start, now)),
        *[
            Timeline(years=years, direction="future", start=now,
                     end=now + timedelta(days=365.2425 * years),
                     periods=_periods(dasha, now, now + timedelta(days=365.2425 * years)))
            for years in (1, 5, 10)
        ],
    ]
    metadata = dasha.get("metadata", {}) if isinstance(dasha.get("metadata"), dict) else {}
    categories = [
        CategoryStatus(
            category=category,
            interpretation_status="pending_expert_review",
            message="No personalized interpretation is published until relevant Parashari rules have verified source passages and reviewer approval.",
        )
        for category in ("personal", "family", "career")
    ]
    asc = kundali.get("ascendant", {})
    evidence = [
        {"type": "calculation", "source": "Navamsha API", "reference": "POST /api/v1/kundali/basic",
         "detail": "Birth-chart calculation returned by the provider; this is calculation provenance, not a classical-text citation."},
        {"type": "calculation", "source": "Navamsha API", "reference": "POST /api/v1/dasha/vimshottari",
         "detail": "Vimshottari Mahadasha periods and year mode returned by the provider."},
    ]
    limitations = [
        "This release provides calculated Dasha timelines, not verified accounts of past events or personalized future predictions.",
        "Personal, family and career interpretations remain withheld until source passages are verified and each rule is approved by the Jyotish reviewer.",
        "The historical timeline is a retrospective view of calculated planetary periods; it does not establish that an event occurred.",
        "Navamsha's Dasha year mode is reported explicitly because its sidereal-year convention may differ from MEDHODYA's local engine convention.",
        "Astrological predictions are traditional interpretations and are not scientifically established.",
    ]
    if birth.accuracy == "approximate":
        limitations.append("Birth time is approximate; Navamsha calculations use the stated time and may shift when the true time differs.")
    return LifeJourneyReport(
        report_version="life-journey-2026.1",
        generated_at=now,
        provider="Navamsha API",
        provider_engine=metadata.get("engine_version") or dasha.get("engine_version"),
        provider_year_mode=dasha.get("year_mode"),
        convention={"ayanamsha": "Lahiri", "node_type": "mean", "observation_point": "topocentric",
                    "provider_ascendant": str(asc.get("zodiac_sign_name", "unavailable"))},
        timelines=horizons,
        categories=categories,
        evidence=evidence,
        review_status="pending_expert_review",
        limitations=limitations,
    )
