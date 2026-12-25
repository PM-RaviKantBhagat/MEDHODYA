"""Transits: where the planets are at any moment, counted from the birth Moon and Lagna. No readings."""

from dataclasses import dataclass
from datetime import UTC, datetime

from medhodya_engine import zodiac
from medhodya_engine.astronomy import EPHEMERIS_VERSION, PLANETS, observe
from medhodya_engine.birth import FIRST_YEAR, LAST_YEAR
from medhodya_engine.chart import Chart, Position
from medhodya_engine.conventions import load_conventions


@dataclass(frozen=True)
class Transit:
    longitude: float
    degree: float
    sign: int
    nakshatra: int
    pada: int
    speed: float  # degrees a day
    retrograde: bool
    from_moon: int | None  # 1 when in the birth Moon's own sign
    from_lagna: int | None


@dataclass(frozen=True)
class Transits:
    ephemeris_version: str
    convention_version: str
    utc: datetime
    moon_sign: int | None  # None when the birth details leave more than one possible sign
    lagna_sign: int | None  # the same, and always None when the birth time is unknown
    planets: dict[str, Transit]


def _birth_sign(position: Position | None) -> int | None:
    return None if position is None or "sign" in position.varies else position.sign


def transits(chart: Chart, when: datetime) -> Transits:
    """`when` must carry a timezone. The settings are the ones the birth chart was made with."""
    if when.utcoffset() is None:
        raise ValueError("the moment must carry a timezone")
    utc = when.astimezone(UTC).replace(tzinfo=None)
    if not FIRST_YEAR <= utc.year <= LAST_YEAR:
        raise ValueError(f"year must be {FIRST_YEAR} to {LAST_YEAR}")
    sky = observe([utc], 0.0, 0.0, load_conventions(chart.convention_version))  # seen from the Earth's centre
    moon, lagna = _birth_sign(chart.planets["moon"]), _birth_sign(chart.ascendant)

    def place(planet: str) -> Transit:
        longitude, speed = float(sky.longitudes[planet][0]), float(sky.speeds[planet][0])
        sign = zodiac.sign(longitude)
        return Transit(
            longitude=longitude,
            degree=zodiac.degree_in_sign(longitude),
            sign=sign,
            nakshatra=zodiac.nakshatra(longitude),
            pada=zodiac.pada(longitude),
            speed=speed,
            retrograde=speed < 0,
            from_moon=None if moon is None else zodiac.house(sign, moon),
            from_lagna=None if lagna is None else zodiac.house(sign, lagna),
        )

    return Transits(
        EPHEMERIS_VERSION, chart.convention_version, utc, moon, lagna, {p: place(p) for p in PLANETS}
    )
