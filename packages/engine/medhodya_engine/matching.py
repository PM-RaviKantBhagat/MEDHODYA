"""Ashtakoota: eight comparisons of two Moons, worth 36 points in all, before a marriage.

Every table, its page and the open questions: docs/RULE_SOURCES.md. Points come from the tables alone. The
exceptions the book allows are listed beside the points and never added to them.
"""

from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import timedelta

import numpy as np

from medhodya_engine import zodiac
from medhodya_engine.astronomy import sun_and_moon, times
from medhodya_engine.birth import BirthInput, resolve
from medhodya_engine.conventions import Conventions, load_conventions

RULES_VERSION = "ashtakoota-2026.1"  # change the rules only under a new version
STEP = timedelta(minutes=10)

# By sign, from Mesha.
LORDS = (
    "mars", "venus", "mercury", "moon", "sun", "mercury",
    "venus", "mars", "jupiter", "saturn", "saturn", "jupiter",
)  # fmt: skip
VARNAS = ("brahmin", "kshatriya", "vaishya", "shudra")  # highest first
VARNA = ("kshatriya", "vaishya", "shudra", "brahmin") * 3

# By Nakshatra, from Ashwini.
YONI = (
    "horse", "elephant", "ram", "serpent", "serpent", "dog", "cat", "ram", "cat",
    "rat", "rat", "cow", "buffalo", "tiger", "buffalo", "tiger", "deer", "deer",
    "dog", "monkey", "mongoose", "monkey", "lion", "horse", "lion", "cow", "elephant",
)  # fmt: skip
GANA = (
    "deva", "manushya", "rakshasa", "manushya", "deva", "manushya", "deva", "deva", "rakshasa",
    "rakshasa", "manushya", "manushya", "deva", "rakshasa", "deva", "rakshasa", "deva", "rakshasa",
    "rakshasa", "manushya", "manushya", "deva", "rakshasa", "rakshasa", "manushya", "manushya", "deva",
)  # fmt: skip
NADI = ("adya", "madhya", "antya", "antya", "madhya", "adya") * 4 + ("adya", "madhya", "antya")

# Tables as printed. Some pairs differ between the two halves of a table: see _pair.
VASHYAS = ("quadruped", "human", "water", "wild", "insect")
VASHYA_POINTS = (
    (2, 0.5, 1, 0, 2),
    (0.5, 2, 0, 0, 0),
    (1, 0, 2, 2, 2),
    (0, 0, 2, 2, 0),
    (1, 0, 1, 0, 2),
)
ANIMALS = (
    "horse", "elephant", "ram", "serpent", "dog", "cat", "rat",
    "cow", "buffalo", "tiger", "deer", "monkey", "mongoose", "lion",
)  # fmt: skip
YONI_POINTS = (
    (4, 2, 2, 3, 2, 2, 2, 1, 0, 1, 3, 3, 2, 1),
    (2, 4, 3, 3, 2, 2, 2, 2, 3, 1, 2, 2, 2, 0),
    (None, 3, 4, 2, 1, 2, 1, 3, 3, 1, 2, 0, 3, 1),  # the first is hidden under a repair to the page
    (3, 3, 2, 4, 2, 1, 1, 1, 1, 2, 2, 2, 0, 2),
    (2, 2, 1, 2, 4, 2, 1, 2, 2, 1, 0, 2, 1, 1),
    (2, 2, 2, 3, 2, 4, 0, 2, 2, 2, 3, 3, 2, 2),
    (2, 2, 1, 1, 1, 0, 4, 2, 2, 2, 2, 2, 2, 1),
    (1, 2, 3, 2, 3, 2, 2, 4, 5, 0, 3, 2, 2, 1),
    (0, 2, 3, 2, 2, 2, 2, 3, 4, 1, 2, 3, 2, 2),
    (1, 2, 1, 1, 1, 1, 2, 1, 1, 4, 1, 1, 2, 2),
    (3, 3, 2, 2, 0, 3, 2, 3, 2, 1, 4, 2, 2, 2),
    (3, 3, 0, 2, 2, 3, 2, 2, 2, 1, 2, 4, 3, 2),
    (2, 3, 3, 0, 1, 2, 1, 2, 2, 2, 2, 3, 4, 2),
    (1, 0, 1, 2, 1, 1, 0, 0, 3, 2, 1, 2, 2, 4),
)
GREAT_ENEMIES = {
    frozenset(pair)
    for pair in (
        ("cow", "tiger"), ("elephant", "lion"), ("horse", "buffalo"), ("dog", "deer"),
        ("serpent", "mongoose"), ("monkey", "ram"), ("cat", "rat"),
    )
}  # fmt: skip

FRIENDS = {
    "sun": {"mars", "jupiter", "moon"},
    "moon": {"mercury", "sun"},
    "mars": {"moon", "jupiter", "sun"},
    "mercury": {"venus", "sun"},
    "jupiter": {"sun", "mars", "moon"},
    "venus": {"mercury", "saturn"},
    "saturn": {"venus", "mercury"},
}
ENEMIES: dict[str, set[str]] = {
    "sun": {"venus", "saturn"},
    "moon": set(),
    "mars": {"mercury"},
    "mercury": {"moon"},
    "jupiter": {"mercury", "venus"},
    "venus": {"moon", "sun"},
    "saturn": {"moon", "sun", "mars"},
}
# What each lord is to the other, in alphabetical order.
LORD_POINTS = {
    ("friend", "friend"): 5.0,
    ("friend", "neutral"): 4.0,
    ("neutral", "neutral"): 3.0,
    ("enemy", "friend"): 1.0,
    ("enemy", "neutral"): 0.5,
    ("enemy", "enemy"): 0.0,
}
# Bride first, then groom. Any other pair gives nothing.
GANA_POINTS = {("manushya", "deva"): 6.0, ("deva", "manushya"): 5.0, ("deva", "rakshasa"): 1.0}


@dataclass(frozen=True)
class Koota:
    name: str
    points: float
    most: int
    bride: str | int
    groom: str | int
    printed_elsewhere: float | None = None  # the higher number, where the book's table gives two


@dataclass(frozen=True)
class Moon:
    sign: int
    nakshatra: int
    pada: int
    vashya: str


@dataclass(frozen=True)
class Match:
    """`kootas`, `bride` and `groom` are None or empty when a birth time leaves the points open."""

    rules_version: str
    convention_version: str
    lowest: float
    highest: float
    bride: Moon | None
    groom: Moon | None
    kootas: tuple[Koota, ...]
    exceptions: tuple[str, ...]


def _vashya(sign: int, degree: float) -> str:
    if sign == 9:
        return "human" if degree < 15 else "quadruped"
    if sign == 10:
        return "quadruped" if degree < 15 else "water"
    return {
        1: "quadruped", 2: "quadruped", 3: "human", 4: "water", 5: "wild", 6: "human",
        7: "human", 8: "insect", 11: "human", 12: "water",
    }[sign]  # fmt: skip


def moon(longitude: float) -> Moon:
    sign = zodiac.sign(longitude)
    return Moon(
        sign=sign,
        nakshatra=zodiac.nakshatra(longitude),
        pada=zodiac.pada(longitude),
        vashya=_vashya(sign, zodiac.degree_in_sign(longitude)),
    )


def _pair(printed: set[float]) -> tuple[float, float | None]:
    """The lower number, and the higher where the two halves of a table disagree."""
    return min(printed), max(printed) if len(printed) > 1 else None


def _yoni(a: str, b: str) -> tuple[float, float | None]:
    if a == b:
        return 4.0, None
    if frozenset((a, b)) in GREAT_ENEMIES:
        return 0.0, None
    i, j = ANIMALS.index(a), ANIMALS.index(b)
    # Only the seven great enmities give 0 and only the same animal gives 4, so other numbers are misprints.
    return _pair({float(p) for p in (YONI_POINTS[i][j], YONI_POINTS[j][i]) if p in (1, 2, 3)})


def _vashya_points(a: str, b: str) -> tuple[float, float | None]:
    i, j = VASHYAS.index(a), VASHYAS.index(b)
    return _pair({float(VASHYA_POINTS[i][j]), float(VASHYA_POINTS[j][i])})


def _regard(a: str, b: str) -> str:
    """What lord b is to lord a."""
    return "friend" if a == b or b in FRIENDS[a] else "enemy" if b in ENEMIES[a] else "neutral"


def _lord_points(a: str, b: str) -> float:
    first, second = sorted((_regard(a, b), _regard(b, a)))
    return LORD_POINTS[first, second]


def _tara(start: int, end: int) -> int:
    """Count from one Nakshatra to the other, both included, and cast out nines: 1 to 9."""
    return (end - start) % 27 % 9 + 1


def _sign_count(start: int, end: int) -> int:
    return (end - start) % 12 + 1


def compare(bride: Moon, groom: Moon) -> tuple[Koota, ...]:
    def by(table: tuple[str, ...], place: Callable[[Moon], int]) -> tuple[str, str]:
        return table[place(bride) - 1], table[place(groom) - 1]

    varna = by(VARNA, lambda m: m.sign)
    lords = by(LORDS, lambda m: m.sign)
    yoni = by(YONI, lambda m: m.nakshatra)
    gana = by(GANA, lambda m: m.nakshatra)
    nadi = by(NADI, lambda m: m.nakshatra)
    # Each one's Tara is counted from the other.
    tara = (_tara(groom.nakshatra, bride.nakshatra), _tara(bride.nakshatra, groom.nakshatra))
    signs = (_sign_count(groom.sign, bride.sign), _sign_count(bride.sign, groom.sign))

    varna_points = float(VARNAS.index(varna[1]) <= VARNAS.index(varna[0]))
    vashya_points, vashya_other = _vashya_points(bride.vashya, groom.vashya)
    yoni_points, yoni_other = _yoni(*yoni)
    return (
        Koota("varna", varna_points, 1, *varna),
        Koota("vashya", vashya_points, 2, bride.vashya, groom.vashya, vashya_other),
        Koota("tara", 1.5 * sum(t not in (3, 5, 7) for t in tara), 3, *tara),
        Koota("yoni", yoni_points, 4, *yoni, yoni_other),
        Koota("graha_maitri", _lord_points(*lords), 5, *lords),
        Koota("gana", 6.0 if gana[0] == gana[1] else GANA_POINTS.get(gana, 0.0), 6, *gana),
        Koota("bhakoot", 0.0 if signs[0] in (2, 5, 6, 8, 9, 12) else 7.0, 7, *signs),
        Koota("nadi", 0.0 if nadi[0] == nadi[1] else 8.0, 8, *nadi),
    )


def exceptions(bride: Moon, groom: Moon, kootas: tuple[Koota, ...]) -> tuple[str, ...]:
    """Where the book says a low Gana, Bhakoot or Nadi is not a fault. A reader's note, not points."""
    points = {k.name: k.points for k in kootas}
    lords = LORDS[bride.sign - 1], LORDS[groom.sign - 1]
    friends = lords[0] != lords[1] and points["graha_maitri"] == 5
    close = (bride.sign == groom.sign and bride.nakshatra != groom.nakshatra) or (
        bride.nakshatra == groom.nakshatra and bride.pada != groom.pada
    )
    found = []
    if points["nadi"] == 0 and close:
        found.append("nadi_close")
    if points["gana"] <= 1 and close:
        found.append("gana_close")
    if points["gana"] <= 1 and friends:
        found.append("gana_friends")
    if points["bhakoot"] == 0 and points["nadi"] > 0:
        if lords[0] == lords[1]:
            found.append("bhakoot_same_lord")
        elif friends:
            found.append("bhakoot_friends")
    return tuple(found)


def _moons(birth: BirthInput, rules: Conventions) -> list[Moon]:
    """Every Moon the birth could have had, in order."""
    span = resolve(birth)
    if "time_happened_twice" in span.warnings:
        return list(dict.fromkeys(m for fold in (0, 1) for m in _moons(replace(birth, fold=fold), rules)))
    count = -(-(span.latest - span.earliest) // STEP)
    width = span.latest - span.earliest
    moments = [span.earliest + width * i / count for i in range(count + 1)] if count else [span.utc]
    longitudes = sun_and_moon(np.asarray(times(moments).tt), rules)[1]
    return list(dict.fromkeys(moon(float(x)) for x in longitudes))


def match(bride: BirthInput, groom: BirthInput, conventions: Conventions | None = None) -> Match:
    rules = conventions or load_conventions()
    hers, his = _moons(bride, rules), _moons(groom, rules)
    results = [(b, g, compare(b, g)) for b in hers for g in his]
    totals = [sum(k.points for k in kootas) for _, _, kootas in results]
    b, g, kootas = results[0]
    # Different Padas of one Nakshatra and sign usually share every point, and only the exceptions differ.
    settled = all(found == kootas for _, _, found in results)
    noted = [exceptions(*result) for result in results]
    return Match(
        rules_version=RULES_VERSION,
        convention_version=rules.version,
        lowest=min(totals),
        highest=max(totals),
        bride=b if len(hers) == 1 else None,
        groom=g if len(his) == 1 else None,
        kootas=kootas if settled else (),
        # Only what holds for every possible birth time.
        exceptions=tuple(e for e in noted[0] if all(e in other for other in noted)) if settled else (),
    )
