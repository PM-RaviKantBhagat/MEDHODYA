"""Panchang for one place and day: the five limbs, the lunar month, and parts of the day.

The day runs from sunrise to the next sunrise. Sources: docs/RULE_SOURCES.md, "Panchang".
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

import numpy as np

from medhodya_engine import astronomy
from medhodya_engine.astronomy import Array
from medhodya_engine.birth import FIRST_YEAR, LAST_YEAR, POLAR_LIMIT, InvalidBirth, _to_utc, _zone
from medhodya_engine.conventions import Conventions, load_conventions

# Which eighth of the daylight, Sunday first.
RAHU = (8, 2, 7, 5, 6, 4, 3)
GULIKA = (7, 6, 5, 4, 3, 2, 1)
YAMAGANDA = (5, 4, 3, 2, 1, 7, 6)
_HOUR = 1 / 24
_LONGEST = 30 * _HOUR  # no Tithi, Nakshatra or Yoga lasts as long as this


@dataclass(frozen=True)
class Span:
    number: int
    start: datetime  # UTC. The first may begin before sunrise, and the last end after the next sunrise
    end: datetime


@dataclass(frozen=True)
class Window:
    start: datetime
    end: datetime


@dataclass(frozen=True)
class LunarMonth:
    """Months are numbered from Chaitra. Both schemes give the same day; only the name can differ."""

    amanta: int
    purnimanta: int
    adhika: bool  # the Sun enters no sign in this month
    kshaya: bool  # the Sun enters two, so the name of the next month is dropped
    shaka_year: int  # years completed, beginning at Chaitra
    vikram_year: int  # as counted in North India, beginning at Chaitra


@dataclass(frozen=True)
class Panchang:
    convention_version: str
    ephemeris_version: str
    weekday: int  # 1 is Sunday
    sunrise: datetime
    sunset: datetime
    next_sunrise: datetime
    moonrise: datetime | None  # None when it does not happen between the two sunrises
    moonset: datetime | None
    tithi: tuple[Span, ...]  # 1 to 30, from the first of the bright half; 15 full moon, 30 new moon
    nakshatra: tuple[Span, ...]  # 1 to 27
    yoga: tuple[Span, ...]  # 1 to 27, from Vishkambha
    karana: tuple[Span, ...]  # 1 Bava to 7 Vishti, 8 Shakuni, 9 Chatushpada, 10 Naga, 11 Kimstughna
    moon_sign: tuple[Span, ...]
    sun_sign: tuple[Span, ...]
    month: LunarMonth
    rahu_kaal: Window
    gulika: Window
    yamaganda: Window


Angle = Callable[[Array], Array]


def karana_name(half: int) -> int:
    """The name of a half Tithi, 1 to 60. Seven repeat eight times; four come once, around the new moon."""
    if half == 1:
        return 11
    return (half - 2) % 7 + 1 if half <= 57 else half - 50


def _moments(tt: Array) -> list[datetime]:
    return astronomy.to_utc(astronomy.at_tt(tt))


def _reach(angle: Angle, tt: Array, unwrapped: Array, targets: Array) -> Array:
    """When a steadily growing angle reaches each target."""
    found = np.interp(targets, unwrapped, tt)
    rate = np.interp(found, tt, np.gradient(unwrapped, tt))
    for _ in range(3):
        found = found - ((angle(found) - targets + 180) % 360 - 180) / rate
    return np.asarray(found)


def _spans(
    angle: Angle, size: float, count: int, sunrise: float, following: float, reach: float
) -> tuple[Span, ...]:
    """Each part of the circle the angle passes through between two sunrises."""
    tt = np.arange(sunrise - reach, following + reach + _HOUR, max(_HOUR, reach / 60))
    unwrapped = np.degrees(np.unwrap(np.radians(angle(tt))))
    steps = np.arange(np.ceil(unwrapped[0] / size), np.floor(unwrapped[-1] / size) + 1)
    edges = _reach(angle, tt, unwrapped, steps * size)
    clock = _moments(edges)
    return tuple(
        Span(int(steps[i]) % count + 1, clock[i], clock[i + 1])
        for i in range(len(edges) - 1)
        if edges[i + 1] > sunrise and edges[i] < following
    )


def _month(sunrise: float, tithi: int, conventions: Conventions) -> LunarMonth:
    def elongation(tt: Array) -> Array:
        sun, moon = astronomy.sun_and_moon(tt, conventions)
        return np.asarray((moon - sun) % 360)

    tt = np.arange(sunrise - 32, sunrise + 32, 0.25)
    unwrapped = np.degrees(np.unwrap(np.radians(elongation(tt))))
    turns = np.arange(np.ceil(unwrapped[0] / 360), np.floor(unwrapped[-1] / 360) + 1) * 360
    new_moons = _reach(elongation, tt, unwrapped, turns)
    first = int(np.searchsorted(new_moons, sunrise, side="right")) - 1
    sun, _ = astronomy.sun_and_moon(new_moons[first : first + 2], conventions)
    before, after = (int(x // 30) for x in sun)  # 0 is Mesha
    entered = (after - before) % 12
    # The month takes its name from the sign the Sun stands in at its first moment: Mina gives Chaitra.
    amanta = (before + 1) % 12 + 1
    adhika = entered == 0
    dark = tithi > 15
    began = _moments(new_moons[first : first + 1])[0]
    # Months ten to twelve can begin after 1 January, while the year they belong to began the spring before.
    year = began.year - 78 - (1 if amanta >= 10 and began.month <= 6 else 0)
    # In the Purnimanta scheme the dark half already carries the name of the month that follows.
    purnimanta = (amanta - 1 + entered) % 12 + 1 if dark else amanta
    return LunarMonth(amanta, purnimanta, adhika, entered == 2, year, year + 135)


def panchang(
    day: date, latitude: float, longitude: float, timezone: str, conventions: Conventions | None = None
) -> Panchang:
    rules = conventions or load_conventions()
    if rules.refraction_arcminutes is None:
        raise ValueError(f"settings {rules.version} came before the Panchang")
    if not FIRST_YEAR <= day.year <= LAST_YEAR:
        raise InvalidBirth("date_out_of_range", f"year must be {FIRST_YEAR} to {LAST_YEAR}")
    if abs(latitude) > POLAR_LIMIT or not -180 <= longitude <= 180:
        raise InvalidBirth("polar_latitude", "sunrise fails on some days this far north or south")
    bend = rules.refraction_arcminutes
    here = (latitude, longitude)
    midnight = _to_utc(datetime.combine(day, time()), _zone(timezone))
    window = astronomy.times([midnight, midnight + timedelta(hours=52)])
    risings = astronomy.crossings("sun", True, window[0], window[1], here, bend)
    settings = astronomy.crossings("sun", False, window[0], window[1], here, bend)
    if len(risings) < 2 or not any(settings > risings[0]):
        raise InvalidBirth("no_sunrise", "the Sun does not rise and set here on this day")
    sunrise, following = float(risings[0]), float(risings[1])
    sunset = float(settings[settings > sunrise][0])

    def moon_crossing(rising: bool) -> datetime | None:
        start, end = astronomy.at_tt(sunrise - 0.1), astronomy.at_tt(following + 0.1)
        found = astronomy.crossings("moon", rising, start, end, here, bend)
        found = found[(found >= sunrise) & (found < following)]
        return _moments(found[:1])[0] if len(found) else None

    def sun(tt: Array) -> Array:
        return astronomy.sun_and_moon(tt, rules)[0]

    def moon(tt: Array) -> Array:
        return astronomy.sun_and_moon(tt, rules)[1]

    def apart(tt: Array) -> Array:
        s, m = astronomy.sun_and_moon(tt, rules)
        return np.asarray((m - s) % 360)

    def together(tt: Array) -> Array:
        s, m = astronomy.sun_and_moon(tt, rules)
        return np.asarray((m + s) % 360)

    star = 360 / 27
    tithi = _spans(apart, 12, 30, sunrise, following, _LONGEST)
    halves = _spans(apart, 6, 60, sunrise, following, _LONGEST)
    rise, dusk, dawn = _moments(np.array([sunrise, sunset, following]))
    weekday = day.isoweekday() % 7  # 0 is Sunday
    eighth = (dusk - rise) / 8

    def part(table: tuple[int, ...]) -> Window:
        return Window(rise + eighth * (table[weekday] - 1), rise + eighth * table[weekday])

    return Panchang(
        convention_version=rules.version,
        ephemeris_version=astronomy.EPHEMERIS_VERSION,
        weekday=weekday + 1,
        sunrise=rise,
        sunset=dusk,
        next_sunrise=dawn,
        moonrise=moon_crossing(True),
        moonset=moon_crossing(False),
        tithi=tithi,
        nakshatra=_spans(moon, star, 27, sunrise, following, _LONGEST),
        yoga=_spans(together, star, 27, sunrise, following, _LONGEST),
        karana=tuple(Span(karana_name(h.number), h.start, h.end) for h in halves),
        moon_sign=_spans(moon, 30, 12, sunrise, following, 3),
        sun_sign=_spans(sun, 30, 12, sunrise, following, 33),
        month=_month(sunrise, tithi[0].number, rules),
        rahu_kaal=part(RAHU),
        gulika=part(GULIKA),
        yamaganda=part(YAMAGANDA),
    )
