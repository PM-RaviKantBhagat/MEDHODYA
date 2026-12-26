from fastapi import APIRouter, Depends
from medhodya_engine import InvalidBirth
from medhodya_engine.matching import match
from pydantic import BaseModel, ConfigDict

from medhodya.limits import Limit
from medhodya.routes.charts import Birth, explain, read

router = APIRouter(tags=["matching"])


class Couple(BaseModel):
    """Used for one calculation. It is not stored or logged."""

    model_config = ConfigDict(extra="forbid")
    bride: Birth
    groom: Birth


class Koota(BaseModel):
    """printed_elsewhere: the higher number, where the two halves of the book's table disagree."""

    model_config = ConfigDict(from_attributes=True)
    name: str
    points: float
    most: int
    bride: str | int
    groom: str | int
    printed_elsewhere: float | None


class Moon(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    sign: int
    nakshatra: int
    pada: int


class Match(BaseModel):
    """kootas is empty when a birth time leaves the points open; lowest and highest then differ or meet."""

    model_config = ConfigDict(from_attributes=True)
    rules_version: str
    convention_version: str
    lowest: float
    highest: float
    bride: Moon | None
    groom: Moon | None
    kootas: list[Koota]
    exceptions: list[str]


@router.post("/matching", dependencies=[Depends(Limit(60, work=0.02))])
def match_couple(couple: Couple) -> Match:
    bride, groom = read(couple.bride), read(couple.groom)
    try:
        return Match.model_validate(match(bride, groom))
    except InvalidBirth as problem:
        raise explain(problem) from None
