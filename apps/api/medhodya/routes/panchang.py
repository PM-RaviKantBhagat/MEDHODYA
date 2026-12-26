from datetime import date, datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from medhodya_engine import InvalidBirth
from medhodya_engine.panchang import panchang
from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from medhodya.errors import ApiError, ErrorCode
from medhodya.limits import Limit
from medhodya.routes.charts import utc

router = APIRouter(tags=["panchang"])
Moment = Annotated[datetime, AfterValidator(utc)]


class Day(BaseModel):
    model_config = ConfigDict(extra="forbid")
    date: date
    latitude: Annotated[float, Field(gt=-90, lt=90)]
    longitude: Annotated[float, Field(ge=-180, le=180)]
    timezone: Annotated[str, Field(max_length=64)]


class Window(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    start: Moment
    end: Moment


class Span(Window):
    number: int


class LunarMonth(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    amanta: int
    purnimanta: int
    adhika: bool
    kshaya: bool
    shaka_year: int
    vikram_year: int


class Panchang(BaseModel):
    """One day, from sunrise to the next sunrise. What each number means: medhodya_engine/panchang.py."""

    model_config = ConfigDict(from_attributes=True)
    convention_version: str
    ephemeris_version: str
    weekday: int
    sunrise: Moment
    sunset: Moment
    next_sunrise: Moment
    moonrise: Moment | None
    moonset: Moment | None
    tithi: list[Span]
    nakshatra: list[Span]
    yoga: list[Span]
    karana: list[Span]
    moon_sign: list[Span]
    sun_sign: list[Span]
    month: LunarMonth
    rahu_kaal: Window
    gulika: Window
    yamaganda: Window


# POST, so that where someone is never appears in a web address or a hosting company's request log.
@router.post("/panchang", dependencies=[Depends(Limit(60, work=0.2))])
def calculate_panchang(day: Day) -> Panchang:
    try:
        return Panchang.model_validate(panchang(day.date, day.latitude, day.longitude, day.timezone))
    except InvalidBirth as problem:
        known = problem.code in ("date_out_of_range", "polar_latitude", "no_sunrise")
        raise ApiError(422, ErrorCode(problem.code) if known else ErrorCode.invalid_request) from None
