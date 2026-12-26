from datetime import UTC, date, datetime, time, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from medhodya_engine import BirthInput, InvalidBirth, calculate
from pydantic import AfterValidator, BaseModel, ConfigDict, Field, computed_field

from medhodya.errors import ApiError, ErrorCode
from medhodya.limits import Limit
from medhodya.rules import shown

router = APIRouter(tags=["charts"])


def _wall_clock(value: time) -> time:
    if value.tzinfo is not None:
        raise ValueError("local time without an offset")
    return value


class Birth(BaseModel):
    """Used for one calculation. It is not stored or logged."""

    model_config = ConfigDict(extra="forbid")
    birth_date: date
    local_time: Annotated[time, AfterValidator(_wall_clock)] | None = None
    accuracy: Literal["exact", "approximate", "unknown"]
    uncertainty_minutes: Annotated[int, Field(ge=1, le=120)] | None = None
    fold: Literal[0, 1] | None = None
    latitude: Annotated[float, Field(gt=-90, lt=90)]
    longitude: Annotated[float, Field(ge=-180, le=180)]
    timezone: Annotated[str, Field(max_length=64)]


def utc(value: datetime) -> datetime:
    return value.replace(microsecond=0, tzinfo=UTC)


class Position(BaseModel):
    """A None in sign, nakshatra, pada, d9 or d10 means the birth time does not settle it; see varies."""

    model_config = ConfigDict(from_attributes=True)
    longitude: float | None
    degree: float | None
    sign: int | None
    nakshatra: int | None
    pada: int | None
    d9: int | None
    d10: int | None
    house: int | None
    retrograde: bool | None
    near_boundary: bool
    varies: dict[str, list[int]]


class Period(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    lord: str
    start: Annotated[datetime, AfterValidator(utc)]
    end: Annotated[datetime, AfterValidator(utc)]
    periods: list["Period"]


class Dasha(BaseModel):
    """Vimshottari periods to the third level. shift_days: how far dates can move with a rough birth time."""

    model_config = ConfigDict(from_attributes=True)
    year_days: float
    shift_days: float
    periods: list[Period]


class Yoga(BaseModel):
    """planets is empty when all seven form it. certain is false when a rough birth time leaves it open."""

    model_config = ConfigDict(from_attributes=True)
    name: str
    planets: list[str]
    exceptions: list[str]
    certain: bool

    @computed_field  # type: ignore[prop-decorator]
    @property
    def approved(self) -> bool:
        """Whether a Jyotishi has approved what the book says of it. Until then a page names it only."""
        return shown(f"yoga.{self.name}")


class Yogas(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    rules_version: str
    found: list[Yoga]


class Ashtakavarga(BaseModel):
    """points: 0 to 8 for each planet in each sign from Mesha. totals: the seven planets added."""

    model_config = ConfigDict(from_attributes=True)
    rules_version: str
    points: dict[str, list[int]]
    totals: list[int]
    certain: bool


class Strength(BaseModel):
    """In Virupas, 60 to a Rupa."""

    model_config = ConfigDict(from_attributes=True)
    place: float
    direction: float
    time: float
    course: float
    motion: float
    natural: float
    aspect: float
    total: float
    needed: int
    strong: bool


class Shadbala(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    rules_version: str
    planets: dict[str, Strength]
    certain: bool


class Chart(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    engine_version: str
    ephemeris_version: str
    timezone_database_version: str
    convention_version: str
    ayanamsa: str
    ayanamsa_degrees: float
    house_system: str
    node_type: str
    utc: Annotated[datetime, AfterValidator(utc)]
    utc_offset_seconds: int
    has_birth_time: bool
    ascendant: Position | None
    planets: dict[str, Position]
    dasha: Dasha | None
    yogas: Yogas | None
    ashtakavarga: Ashtakavarga | None
    shadbala: Shadbala | None
    warnings: list[str]


def _tomorrow_somewhere() -> date:
    """The latest calendar date anywhere on Earth right now."""
    return (datetime.now(UTC) + timedelta(hours=14)).date()


def read(birth: Birth) -> BirthInput:
    if birth.birth_date > _tomorrow_somewhere():
        raise ApiError(422, ErrorCode.birth_in_future)
    try:
        return BirthInput(**birth.model_dump())
    except InvalidBirth as problem:
        raise explain(problem) from None


def explain(problem: InvalidBirth) -> ApiError:
    """Raise it "from None": the original message must not reach a log with details of the birth."""
    known = problem.code in ("date_out_of_range", "time_skipped", "polar_latitude")
    code = ErrorCode(problem.code) if known else ErrorCode.birth_invalid
    return ApiError(422, code, {"reason": problem.code})


# Open to people without an account, as approved in the blueprint. Nothing about the birth is kept.
@router.post("/charts/calculate", dependencies=[Depends(Limit(60, work=0.1))])
def calculate_chart(birth: Birth) -> Chart:
    try:
        return Chart.model_validate(calculate(read(birth)))
    except InvalidBirth as problem:
        raise explain(problem) from None
