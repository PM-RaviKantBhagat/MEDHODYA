"""Birth details, and turning a local clock time into an exact moment."""

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta, timezone, tzinfo
from functools import lru_cache
from importlib.resources import files
from typing import Literal
from zoneinfo import ZoneInfo

FIRST_YEAR, LAST_YEAR = 1800, 2100
# Beyond the polar circles the ecliptic can lie along the horizon, and programs disagree by half a circle.
POLAR_LIMIT = 66.0
# India's clocks were settled only after the war. Some cities kept their own time beside the national one.
INDIA_SETTLED = date(1956, 1, 1)
Accuracy = Literal["exact", "approximate", "unknown"]


class InvalidBirth(ValueError):
    """The details cannot describe a real moment. `code` is stable; the text is for developers."""

    def __init__(self, code: str, text: str) -> None:
        super().__init__(text)
        self.code = code


@dataclass(frozen=True)
class BirthInput:
    birth_date: date
    latitude: float
    longitude: float  # east is positive
    timezone: str  # IANA name, for example Asia/Kolkata
    local_time: time | None = None  # as the clock on the wall showed it
    accuracy: Accuracy = "exact"
    uncertainty_minutes: int | None = None
    utc_offset_override_minutes: int | None = None  # a documented exception, for example Bombay time
    fold: Literal[0, 1] | None = None  # which pass, when the clock showed this time twice

    def __post_init__(self) -> None:
        if not FIRST_YEAR <= self.birth_date.year <= LAST_YEAR:
            raise InvalidBirth("date_out_of_range", f"year must be {FIRST_YEAR} to {LAST_YEAR}")
        if not -90 < self.latitude < 90 or not -180 <= self.longitude <= 180:
            raise InvalidBirth("place_invalid", "latitude or longitude out of range")
        if abs(self.latitude) > POLAR_LIMIT:
            raise InvalidBirth("polar_latitude", "the Lagna is not well defined this far north or south")
        if (self.accuracy == "unknown") != (self.local_time is None):
            raise InvalidBirth("birth_time_required", "a time is needed unless accuracy is unknown")
        if (self.accuracy == "approximate") != (self.uncertainty_minutes is not None):
            raise InvalidBirth(
                "uncertainty_required", "approximate times, and only those, need an uncertainty"
            )
        if self.uncertainty_minutes is not None and not 1 <= self.uncertainty_minutes <= 720:
            raise InvalidBirth("uncertainty_invalid", "uncertainty must be 1 to 720 minutes")
        if self.local_time is not None and self.local_time.tzinfo is not None:
            raise InvalidBirth("birth_time_invalid", "the time must not carry a timezone")
        if self.utc_offset_override_minutes is not None and abs(self.utc_offset_override_minutes) > 900:
            raise InvalidBirth("offset_invalid", "offset must be within 15 hours")
        _zone(self.timezone)


@dataclass(frozen=True)
class Moment:
    """The moment positions are given for, and the span the birth could have happened in."""

    utc: datetime
    earliest: datetime
    latest: datetime
    utc_offset_seconds: int
    warnings: tuple[str, ...]


@lru_cache
def _zone(name: str) -> ZoneInfo:
    """Always the pinned tzdata package, never the machine's own copy, so results do not vary by server."""
    parts = name.split("/")
    if not name or any(
        not p or not p.replace("_", "").replace("-", "").replace("+", "").isalnum() for p in parts
    ):
        raise InvalidBirth("timezone_unknown", "not an IANA timezone name")
    resource = files("tzdata").joinpath("zoneinfo", *parts)
    if not resource.is_file():
        raise InvalidBirth("timezone_unknown", "not an IANA timezone name")
    with resource.open("rb") as file:
        try:
            return ZoneInfo.from_file(file, key=name)
        except ValueError as exc:
            raise InvalidBirth("timezone_unknown", "not an IANA timezone name") from exc


def _to_utc(local: datetime, zone: tzinfo) -> datetime:
    return local.replace(tzinfo=zone).astimezone(UTC).replace(tzinfo=None)


def _exists(local: datetime, zone: tzinfo) -> bool:
    back = _to_utc(local, zone).replace(tzinfo=UTC).astimezone(zone)
    return back.replace(tzinfo=None, fold=0) == local.replace(fold=0)


def resolve(birth: BirthInput) -> Moment:
    override = birth.utc_offset_override_minutes
    zone: tzinfo = _zone(birth.timezone) if override is None else timezone(timedelta(minutes=override))
    warnings: list[str] = []
    if (
        override is None
        and birth.timezone in ("Asia/Kolkata", "Asia/Calcutta")
        and birth.birth_date < INDIA_SETTLED
    ):
        warnings.append("historical_offset_check")

    if birth.local_time is None:
        # The whole local day. Positions are given for its middle.
        day = datetime.combine(birth.birth_date, time())
        earliest, latest = _to_utc(day, zone), _to_utc(day + timedelta(days=1), zone)
        middle = earliest + (latest - earliest) / 2
        offset = middle.replace(tzinfo=UTC).astimezone(zone).utcoffset()
        return Moment(middle, earliest, latest, _seconds(offset), (*warnings, "birth_time_unknown"))

    local = datetime.combine(birth.birth_date, birth.local_time).replace(fold=birth.fold or 0)
    if not _exists(local, zone):
        raise InvalidBirth("time_skipped", "clocks jumped over this time on that day")
    if birth.fold is None and _to_utc(local, zone) != _to_utc(local.replace(fold=1), zone):
        warnings.append("time_happened_twice")
    utc = _to_utc(local, zone)
    spread = timedelta(minutes=birth.uncertainty_minutes or 0)
    if spread:
        warnings.append("birth_time_approximate")
    offset = local.replace(tzinfo=zone).utcoffset()
    return Moment(utc, utc - spread, utc + spread, _seconds(offset), tuple(warnings))


def _seconds(offset: timedelta | None) -> int:
    return round((offset or timedelta()).total_seconds())
