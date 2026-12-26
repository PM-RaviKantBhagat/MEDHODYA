from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from medhodya_engine import InvalidBirth
from medhodya_engine.muhurat import MOST_DAYS, muhurat
from pydantic import BaseModel, ConfigDict, Field

from medhodya.errors import ApiError, ErrorCode
from medhodya.limits import Limit
from medhodya.routes.panchang import Moment

router = APIRouter(tags=["muhurat"])


class Search(BaseModel):
    model_config = ConfigDict(extra="forbid")
    occasion: Literal[
        "marriage", "griha_pravesh", "shop", "naming", "first_food", "mundan", "first_letters", "studies"
    ]
    date: date
    days: Annotated[int, Field(ge=1, le=MOST_DAYS)]
    latitude: Annotated[float, Field(gt=-90, lt=90)]
    longitude: Annotated[float, Field(ge=-180, le=180)]
    timezone: Annotated[str, Field(max_length=64)]


class Good(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    start: Moment
    end: Moment
    tithi: int
    nakshatra: int


class Day(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    date: date
    weekday: int
    sunrise: Moment
    sunset: Moment
    times: list[Good]
    cautions: list[str]


class Closed(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    reason: str
    first: date
    last: date


class Muhurat(BaseModel):
    """Only days with a time are listed. What is and is not checked: medhodya_engine/muhurat.py."""

    model_config = ConfigDict(from_attributes=True)
    rules_version: str
    convention_version: str
    occasion: str
    days: list[Day]
    closed: list[Closed]


@router.post("/muhurat", dependencies=[Depends(Limit(10, work=0.8))])
def find_muhurat(search: Search) -> Muhurat:
    try:
        found = muhurat(
            search.occasion, search.date, search.days, search.latitude, search.longitude, search.timezone
        )
    except InvalidBirth as problem:
        known = problem.code in ("date_out_of_range", "polar_latitude", "no_sunrise")
        raise ApiError(422, ErrorCode(problem.code) if known else ErrorCode.invalid_request) from None
    return Muhurat.model_validate(found)
