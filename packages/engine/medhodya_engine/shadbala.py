"""Shadbala, the six strengths of the seven planets, by Brihat Parashara Hora Shastra, later part, chapter 2.

Verse numbers are those of the 1899 edition by Shridhar Jatashankar. Passages and open questions:
docs/RULE_SOURCES.md. Strengths are in Virupas: 60 make one Rupa.
"""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from math import floor

import numpy as np

from medhodya_engine import astronomy
from medhodya_engine.conventions import Conventions
from medhodya_engine.matching import ENEMIES, FRIENDS, LORDS
from medhodya_engine.yogas import SEVEN
from medhodya_engine.zodiac import degree_in_sign, house, navamsa_sign, sign

RULES_VERSION = "shadbala-2026.1"  # change the rules only under a new version

DEEPLY_EXALTED = {  # earlier part, 2.46 to 2.48
    "sun": 10, "moon": 33, "mars": 298, "mercury": 165, "jupiter": 95, "venus": 357, "saturn": 200,
}  # fmt: skip
# 2.49 to 2.52: the Moolatrikona sign, and the degree where it ends and the planet's own part begins.
MOOLATRIKONA = {
    "sun": (5, 20), "moon": (2, 30), "mars": (1, 12), "mercury": (6, 20),
    "jupiter": (9, 10), "venus": (7, 15), "saturn": (11, 20),
}  # fmt: skip
STANDING = {2: 20.0, 1: 15.0, 0: 10.0, -1: 4.0, -2: 2.0}  # verse 9: close friend to close enemy
FEMALE, NEUTER = ("moon", "venus"), ("mercury", "saturn")
BENEFICS = ("moon", "mercury", "jupiter", "venus")  # verse 17
DAY_STRONG = ("sun", "jupiter", "venus")  # verse 15. Mercury is always strong
THIRDS = ("mercury", "sun", "saturn", "moon", "venus", "mars")  # verse 19: of the day, then of the night
NATURAL = {  # verses 31 and 32
    "sun": 60.0, "moon": 51.0, "mars": 17.0, "mercury": 26.0, "jupiter": 34.0, "venus": 43.0, "saturn": 9.0,
}  # fmt: skip
NEEDED = {  # verses 39 and 40
    "sun": 390, "moon": 360, "mars": 300, "mercury": 420, "jupiter": 390, "venus": 330, "saturn": 300,
}  # fmt: skip
SPECIAL_ASPECTS = {"saturn": ((3, 10), 45), "jupiter": ((5, 9), 30), "mars": ((4, 8), 15)}  # verses 6 and 7
WEEK = ("sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn")
HOURS = ("sun", "venus", "mercury", "moon", "saturn", "jupiter", "mars")
# The day count in the commentary to verse 20 stands at 118296 on Thursday 15 February 1844.
_COUNT_BEGAN = date(1844, 2, 15).toordinal() - 118296


@dataclass(frozen=True)
class Strength:
    place: float  # Sthana
    direction: float  # Dig
    time: float  # Kala
    course: float  # Ayana, which the book counts together with motion
    motion: float  # Cheshta
    natural: float  # Naisargika
    aspect: float  # Drik, which can be negative
    total: float
    needed: int

    @property
    def strong(self) -> bool:
        """Verses 39 to 41."""
        return self.total >= self.needed


@dataclass(frozen=True)
class Shadbala:
    rules_version: str
    planets: dict[str, Strength]
    certain: bool  # False when the birth time is rough: the numbers are for the stated moment


def _fold(arc: float) -> float:
    """The shorter way round, 0 to 180."""
    arc %= 360
    return min(arc, 360 - arc)


def exaltation(planet: str, longitude: float) -> float:
    """Verse 8: a third of the distance from the deepest fall."""
    return _fold(longitude - DEEPLY_EXALTED[planet] - 180) / 3


def division_lords(longitude: float) -> tuple[str, ...]:
    """Rulers of the sign, Hora, Drekkana, Saptamsa, Navamsa, Dvadasamsa and Trimsamsa (3.55 to 3.77)."""
    s, degree = sign(longitude), degree_in_sign(longitude)
    odd = s % 2 == 1

    def lord(number: int) -> str:
        return LORDS[(number - 1) % 12]

    def part(count: int) -> int:
        return min(count - 1, floor(degree * count / 30 + 1e-9))

    parts = ((5, "mars"), (10, "saturn"), (18, "jupiter"), (25, "mercury"), (30, "venus"))
    along = degree if odd else 30 - degree
    thirtieth = next(ruler for end, ruler in parts if (along < end if odd else along <= end))
    return (
        lord(s),
        "sun" if odd == (part(2) == 0) else "moon",
        lord(s + 4 * part(3)),
        lord(s + part(7) + (0 if odd else 6)),
        lord(navamsa_sign(longitude)),
        lord(s + part(12)),
        thirtieth,
    )


def relation(planet: str, other: str, signs: dict[str, int]) -> int:
    """2.53 to 2.58: natural and passing friendship together, 2 for a close friend to -2 for a close enemy."""
    natural = (other in FRIENDS[planet]) - (other in ENEMIES[planet])
    passing = 1 if house(signs[other], signs[planet]) in (2, 3, 4, 10, 11, 12) else -1
    return natural + passing


def seven_divisions(planet: str, longitudes: dict[str, float]) -> float:
    """Verse 9."""
    longitude = longitudes[planet]
    signs = {p: sign(x) for p, x in longitudes.items()}
    points = [
        30.0 if lord == planet else STANDING[relation(planet, lord, signs)]
        for lord in division_lords(longitude)
    ]
    moolatrikona, end = MOOLATRIKONA[planet]
    if sign(longitude) == moolatrikona and degree_in_sign(longitude) < end:
        points[0] = 45.0
    return sum(points)


def _place(planet: str, longitudes: dict[str, float], lagna: float) -> float:
    longitude = longitudes[planet]
    s = sign(longitude)
    wanted = 0 if planet in FEMALE else 1
    matching = 15.0 * sum(n % 2 == wanted for n in (s, navamsa_sign(longitude)))  # verse 10
    angle = (60.0, 30.0, 15.0)[(house(s, sign(lagna)) - 1) % 3]  # verse 11
    third = 2 if planet in FEMALE else 1 if planet in NEUTER else 0  # verses 11 and 12
    decanate = 15.0 if min(2, floor(degree_in_sign(longitude) / 10 + 1e-9)) == third else 0.0
    return exaltation(planet, longitude) + seven_divisions(planet, longitudes) + matching + angle + decanate


def direction(planet: str, longitude: float, lagna: float, midheaven: float) -> float:
    """Verse 13: a third of the distance from the point where the planet has no strength."""
    weakest = {
        "sun": midheaven + 180, "mars": midheaven + 180, "jupiter": lagna + 180, "mercury": lagna + 180,
        "saturn": lagna, "venus": midheaven, "moon": midheaven,
    }  # fmt: skip
    return _fold(longitude - weakest[planet]) / 3


def day_or_night(planet: str, from_noon: float) -> float:
    """Verses 14 to 16. `from_noon` is the Sun's distance from the meridian in degrees."""
    if planet == "mercury":
        return 60.0
    return 60 - from_noon / 3 if planet in DAY_STRONG else from_noon / 3


def fortnight(planet: str, sun: float, moon: float) -> float:
    """Verses 16 to 18."""
    bright = _fold(moon - sun) / 3
    return bright if planet in BENEFICS else 60 - bright


def day_lords(day: date) -> tuple[str, str, str]:
    """Lords of the year of 360 days, the month of 30 and the weekday, by the commentary to verse 20."""
    count = day.toordinal() - _COUNT_BEGAN
    year = (count + 125) // 360 * 3 + 2
    month = (count + 5) // 30 * 2 + 3
    return WEEK[year % 7], WEEK[month % 7], WEEK[day.isoweekday() % 7]


def hour_lord(ruler: str, sun: float, lagna: float) -> str:
    """The commentary to verse 20: an hour for each 15 degrees the Lagna has gone past the Sun."""
    return HOURS[(HOURS.index(ruler) + floor((lagna - sun) % 360 / 15)) % 7]


def course(planet: str, tropical: float) -> float:
    """Ayana, verses 21 to 25: from the distance to the equinox, by steps of 45, 33 and 12."""
    arc = tropical % 360
    north = arc < 180
    bhuja = min(arc % 180, 180 - arc % 180)
    gained = float(np.interp(bhuja, (0, 30, 60, 90), (0, 45, 78, 90)))
    if planet != "mercury" and north == (planet in ("moon", "saturn")):
        gained = -gained
    return (90 + gained) / 3 * (2 if planet == "sun" else 1)


def motion(planet: str, longitude: float, tropical: float, mean: dict[str, float]) -> float:
    """Cheshta, verses 28 to 30."""
    if planet in ("sun", "moon"):
        return _fold(tropical + 90) / 3
    inner = planet in ("mercury", "venus")
    middle, fast = (mean["sun"], mean[planet]) if inner else (mean[planet], mean["sun"])
    halfway = longitude + ((middle - longitude + 180) % 360 - 180) / 2
    return _fold(fast - halfway) / 3


def aspect(planet: str, start: float, end: float) -> float:
    """Verses 3 to 7: how strongly a planet at `start` looks at `end`."""
    arc = (end - start) % 360
    # 30 to 60 degrees, 60 to 90 and so on. Nothing at all below 30 and above 300.
    value = float(np.interp(arc, (0, 30, 60, 90, 120, 150, 180, 300, 360), (0, 0, 15, 45, 30, 0, 60, 0, 0)))
    places, extra = SPECIAL_ASPECTS.get(planet, ((), 0))
    return value + (extra if house(sign(end), sign(start)) in places else 0)


def _daylight(tt: float, place: tuple[float, float], bend: float) -> tuple[float, int] | None:
    """The sunrise that began this day, and which third of the day (0 to 2) or night (3 to 5) it is."""
    start, end = astronomy.at_tt(tt - 1.5), astronomy.at_tt(tt + 1.5)
    risings = astronomy.crossings("sun", True, start, end, place, bend)
    settings = astronomy.crossings("sun", False, start, end, place, bend)
    before, after = risings[risings <= tt], risings[risings > tt]
    if not len(before) or not len(after):
        return None
    rise, following = float(before[-1]), float(after[0])
    between = settings[(settings > rise) & (settings < following)]
    if not len(between):
        return None
    dusk = float(between[0])
    if tt < dusk:
        return rise, min(2, floor(3 * (tt - rise) / (dusk - rise)))
    return rise, 3 + min(2, floor(3 * (tt - dusk) / (following - dusk)))


def shadbala(
    longitudes: dict[str, float],
    lagna: float,
    utc: datetime,
    utc_offset_seconds: int,
    place: tuple[float, float],
    rules: Conventions,
    certain: bool,
) -> Shadbala | None:
    """None where the Sun did not rise and set that day, or when the settings give no horizon."""
    if rules.refraction_arcminutes is None:
        return None
    t = astronomy.times([utc])
    light = _daylight(float(t.tt[0]), place, rules.refraction_arcminutes)
    if light is None:
        return None
    rise, third = light
    began = astronomy.to_utc(astronomy.at_tt(np.array([rise])))[0] + timedelta(seconds=utc_offset_seconds)
    midheaven = float(astronomy.midheaven(t, place[1], rules)[0])
    from_noon = float(astronomy.sun_from_noon(t, place[1])[0])
    ayanamsa = float(astronomy.ayanamsa(t.tt, rules)[0])
    mean = {p: float(x[0]) for p, x in astronomy.mean_longitudes(t.tt, rules).items()}
    year, month, day = day_lords(began.date())
    # For a few minutes after sunrise the Sun's centre is still below the horizon, just past the Lagna.
    risen = longitudes["sun"] if third or (lagna - longitudes["sun"]) % 360 < 180 else lagna
    hour = hour_lord(day, risen, lagna)

    def strength(planet: str) -> Strength:
        longitude = longitudes[planet]
        tropical = longitude + ayanamsa
        parts = {
            "place": _place(planet, longitudes, lagna),
            "direction": direction(planet, longitude, lagna, midheaven),
            "time": day_or_night(planet, from_noon)
            + fortnight(planet, longitudes["sun"], longitudes["moon"])
            + (60 if planet in ("jupiter", THIRDS[third]) else 0)
            + 15 * (planet == year)
            + 30 * (planet == month)
            + 45 * (planet == day)
            + 60 * (planet == hour),
            "course": course(planet, tropical),
            "motion": motion(planet, longitude, tropical, mean),
            "natural": NATURAL[planet],
            "aspect": sum(
                aspect(other, longitudes[other], longitude) * (1 if other in BENEFICS else -1)
                for other in SEVEN
                if other != planet
            )
            / 4,
        }
        return Strength(**parts, total=sum(parts.values()), needed=NEEDED[planet])

    return Shadbala(RULES_VERSION, {p: strength(p) for p in SEVEN}, certain)
