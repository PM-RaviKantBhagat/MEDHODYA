"""Vimshottari Dasha: 120 years shared among nine lords, starting from the Moon's Nakshatra at birth.

Order, years, starting point and the share already used up: docs/RULE_SOURCES.md.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta

from medhodya_engine import zodiac

# Lords in order from Ashwini, with their years.
YEARS = {
    "ketu": 7, "venus": 20, "sun": 6, "moon": 10, "mars": 7,
    "rahu": 18, "jupiter": 16, "saturn": 19, "mercury": 17,
}  # fmt: skip
LORDS = tuple(YEARS)
CYCLE = sum(YEARS.values())
NAKSHATRA = 360 / 27  # degrees


@dataclass(frozen=True)
class Period:
    lord: str
    start: datetime  # UTC. The first periods begin before the birth
    end: datetime
    periods: tuple["Period", ...]  # the nine parts, less any that ended before the birth


@dataclass(frozen=True)
class Dasha:
    year_days: float
    # How far every date can move, in days, when the birth time is only roughly known.
    shift_days: float
    periods: tuple[Period, ...]


def _order(lord: str) -> tuple[str, ...]:
    at = LORDS.index(lord)
    return LORDS[at:] + LORDS[:at]


def _divide(first: str, start: datetime, days: float, depth: int, birth: datetime) -> tuple[Period, ...]:
    found, passed = [], 0
    for lord in _order(first):
        begins = start + timedelta(days=days * passed / CYCLE)
        passed += YEARS[lord]
        ends = start + timedelta(days=days * passed / CYCLE)
        if ends > birth:
            length = days * YEARS[lord] / CYCLE
            parts = _divide(lord, begins, length, depth - 1, birth) if depth > 1 else ()
            found.append(Period(lord, begins, ends, parts))
    return tuple(found)


def _begins(moon: float, birth: datetime, year_days: float) -> tuple[str, datetime]:
    """The first lord, and when its period began. The share of the Nakshatra crossed is the share used up."""
    lord = LORDS[(zodiac.nakshatra(moon) - 1) % 9]
    used = max(0.0, moon % 360 / NAKSHATRA - (zodiac.nakshatra(moon) - 1))
    return lord, birth - timedelta(days=used * YEARS[lord] * year_days)


def vimshottari(moments: list[datetime], moon: list[float], year_days: float) -> Dasha | None:
    """`moments` and `moon` hold the stated birth first, then the span it could have happened in.

    None when the Moon could have been in two Nakshatras: the first lord, and so every date, is unsettled.
    """
    starts = [_begins(m, t, year_days) for t, m in zip(moments, moon, strict=True)]
    if len({lord for lord, _ in starts}) > 1:
        return None
    lord, start = starts[0]
    shift = max(abs(begins - start) for _, begins in starts)
    periods = _divide(lord, start, CYCLE * year_days, 3, moments[0])
    return Dasha(year_days, shift / timedelta(days=1), periods)
