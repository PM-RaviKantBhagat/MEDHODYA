from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, StringConstraints

from medhodya.limits import Limit
from medhodya.services import places

router = APIRouter(tags=["places"])


class PlaceQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)]


class Place(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    name_hi: str | None
    region: str | None
    region_hi: str | None
    country: str
    latitude: float
    longitude: float
    timezone: str


# POST, so that a birthplace never appears in a web address or a hosting company's request log.
@router.post("/places/search", dependencies=[Depends(Limit(600))])
def search(body: PlaceQuery) -> list[Place]:
    return [Place.model_validate(p) for p in places.search(body.query)]
