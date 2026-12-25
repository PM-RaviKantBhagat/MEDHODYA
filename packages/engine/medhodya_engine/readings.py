"""Which passages of the old books a chart meets: planets in signs and houses, the Moon's Nakshatra, the
rising sign, planets together, and what kind of Dasha each planet gives.

The engine names rules only, by key. Their words are in the API's data/readings.toml. Passages, choices and
open questions: docs/RULE_SOURCES.md. "BJ" is Brihat Jataka and "JC" is Jataka Chandrika. Rahu and Ketu are in
JC only.
"""

from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, replace
from itertools import combinations
from typing import Literal, TypeVar

import numpy as np

from medhodya_engine import astronomy, zodiac
from medhodya_engine.astronomy import Array
from medhodya_engine.matching import ENEMIES, FRIENDS, LORDS
from medhodya_engine.shadbala import DEEPLY_EXALTED, SPECIAL_ASPECTS
from medhodya_engine.yogas import BENEFICS, EXALTED, SEVEN, Signs

RULES_VERSION = "readings-2026.1"  # change the rules only under a new version

Outlook = Literal["good", "hard", "mixed", "open"]
NODES = ("rahu", "ketu")
MOOLATRIKONA = {  # BJ 1.14: the whole sign, unlike the degrees Parashara gives
    "sun": 5, "moon": 2, "mars": 1, "mercury": 6, "jupiter": 9, "venus": 7, "saturn": 11,
}  # fmt: skip
HELPED = frozenset({"exalted", "moolatrikona", "own", "friend"})
HARMED = frozenset({"fallen", "enemy"})

# BJ 20.11 and its note: how much of the good and of the hard effects of a house comes to pass. For a neutral
# sign the verse has no fraction. Garga, in the note to 20.10, says "neither more nor less".
SHARES = {
    "exalted": ("full", "none"),
    "moolatrikona": ("three_quarters", "under_quarter"),
    "own": ("half", "quarter"),
    "friend": ("quarter", "half"),
    "neutral": ("as_given", "as_given"),
    "enemy": ("under_quarter", "three_quarters"),
    "fallen": ("none", "full"),
}
# BJ 20.1, 20.4 and 20.9: rising signs in which a planet in the Lagna has effects of its own.
OWN_WORDS = {
    "sun": frozenset({1, 4, 5, 7}),
    "moon": frozenset({1, 2, 4}),
    "saturn": frozenset({7, 9, 10, 11, 12}),
}

# Surya Siddhanta 9.6 to 9.8 and 10.1: degrees of rising or setting time from the Sun. The smaller number of
# Mercury and Venus is for the near side of the Sun, where they are retrograde.
SEEN = {
    "moon": (12, 12), "mars": (17, 17), "mercury": (12, 14), "jupiter": (11, 11), "venus": (8, 10),
    "saturn": (15, 15),
}  # fmt: skip


@dataclass(frozen=True)
class Reading:
    """A passage that fits. The shares are for houses only: how much of the good and hard effects comes."""

    rule: str
    planets: tuple[str, ...] = ()
    standing: str | None = None
    good: str | None = None
    hard: str | None = None
    certain: bool = True  # False when only part of the span of a rough birth time gives it


@dataclass(frozen=True)
class DashaKind:
    """BJ 8.5 to 8.7. "open" when those verses name no kind for the planet."""

    kind: Outlook
    certain: bool


@dataclass(frozen=True)
class Lordship:
    """JC 5 to 10: how a planet acts in its Vimshottari period, by the houses it owns."""

    houses: tuple[int, ...]
    reasons: tuple[str, ...]
    tone: Outlook


@dataclass(frozen=True)
class Node:
    """JC 12: Rahu and Ketu give the results of the house they stand in and of the planets with them."""

    house: int
    companions: tuple[str, ...]


@dataclass(frozen=True)
class Readings:
    rules_version: str
    found: tuple[Reading, ...]
    hidden: tuple[str, ...]  # planets lost in the Sun's light at the stated moment
    dashas: dict[str, DashaKind]
    lords: dict[str, Lordship]  # empty, as is nodes, unless the birth time settles the houses
    nodes: dict[str, Node]


def standing(planet: str, sign: int) -> str:
    if sign == EXALTED[planet]:
        return "exalted"
    if sign == (EXALTED[planet] + 5) % 12 + 1:
        return "fallen"
    if sign == MOOLATRIKONA[planet]:
        return "moolatrikona"
    lord = LORDS[sign - 1]
    if lord == planet:
        return "own"
    return "friend" if lord in FRIENDS[planet] else "enemy" if lord in ENEMIES[planet] else "neutral"


def dasha_kind(planet: str, longitude: float) -> Outlook:
    sign, d9 = zodiac.sign(longitude), zodiac.navamsa_sign(longitude)
    here, there = standing(planet, sign), standing(planet, d9)
    if here in HARMED and (there in HELPED or sign == d9):
        return "mixed"  # 8.7, note c
    if here == "fallen":
        return "hard"  # 8.5, Rikta and Anishta
    if here in HELPED and there in HARMED:
        return "mixed"  # 8.7, taken before 8.6 because it speaks of a planet in a good position
    if here == "exalted":
        return "good"  # 8.5, Sampurna and Purna
    leaving = (longitude - DEEPLY_EXALTED[planet]) % 360 < 180  # between deepest exaltation and deepest fall
    if leaving and there in {"friend", "own", "exalted"}:
        return "mixed"  # 8.6, Madhyama
    if not leaving and there in HARMED:
        return "hard"  # 8.6, Adhama
    return "open"


def lordship(planet: str, lagna: int) -> Lordship:
    houses = tuple(h for h in range(1, 13) if LORDS[(lagna + h - 2) % 12] == planet)
    reasons = []
    for h in houses:
        if h in (1, 5, 9):  # the note to stanza 6 counts the first house among the trines
            reasons.append("trine")
        elif h in (3, 6, 11):
            reasons.append("three_six_eleven")
        elif h in (4, 7, 10):
            # Stanza 10 counts the Moon with the benefics here, though the least harmful of them.
            reasons.append("angle_benefic" if planet in (*BENEFICS, "moon") else "angle_malefic")
        elif h == 8:
            if planet in ("sun", "moon"):
                reasons.append("eighth_harmless")
            elif 1 not in houses:
                reasons.append("eighth")
        else:
            reasons.append("two_twelve")
    good = {"trine", "angle_malefic"} & set(reasons)
    hard = {"three_six_eleven", "angle_benefic", "eighth"} & set(reasons)
    tone: Outlook = "mixed" if good and hard else "good" if good else "hard" if hard else "open"
    return Lordship(houses, tuple(dict.fromkeys(reasons)), tone)


def sees(planet: str, frm: int, to: int) -> bool:
    """A full sight of one sign from another: the 7th, and the special ones of Mars, Jupiter and Saturn."""
    return zodiac.house(to, frm) in (7, *SPECIAL_ASPECTS.get(planet, ((),))[0])


def hidden(tt: Array, speeds: dict[str, float], latitude: float) -> frozenset[str]:
    """Planets lost in the Sun's light. They are seen if they rise or set far enough from the Sun."""
    sun_ra, sun_dec, _ = astronomy.equatorial("sun", tt)
    tilt = np.tan(np.radians(latitude))

    def gained(declination: Array) -> Array:
        return np.asarray(np.degrees(np.arcsin(np.clip(tilt * np.tan(np.radians(declination)), -1, 1))))

    lost = set()
    for planet, (near, far) in SEEN.items():
        ra, dec, _ = astronomy.equatorial(planet, tt)
        ahead, more = (ra - sun_ra + 180) % 360 - 180, gained(dec) - gained(sun_dec)
        if float(np.max(np.abs(ahead) + more)) < (near if speeds[planet] < 0 else far):
            lost.add(planet)
    return frozenset(lost)


def _houses(s: Signs) -> Iterator[Reading]:
    for p in SEVEN:
        h, stands = s.house(p), standing(p, s.planets[p])
        rule = f"{p}.house.{h}"
        if h == 1 and s.lagna in OWN_WORDS.get(p, ()):
            rule = f"{p}.house.1.{s.lagna}"
        yield Reading(rule, (p,), stands)
    if s.planets["venus"] == EXALTED["venus"]:
        yield Reading("venus.house.pisces", ("venus",), "exalted")  # 20.8
    seventh = (s.lagna + 5) % 12 + 1
    helpers = tuple(
        p
        for p in SEVEN
        if (p in BENEFICS or p == LORDS[seventh - 1])
        and (s.planets[p] == seventh or sees(p, s.planets[p], seventh))
    )
    if helpers:
        yield Reading("seventh.held", helpers)  # 23.1


def _found(lagna: int | None, longitudes: dict[str, float]) -> Iterator[Reading]:
    signs = {p: zodiac.sign(longitudes[p]) for p in SEVEN}
    if lagna is not None:
        yield Reading(f"rising.{lagna}")
    yield Reading(f"moon.star.{zodiac.nakshatra(longitudes['moon'])}", ("moon",))
    for p, sign in signs.items():
        # 18.1 has other words for the Sun in its exaltation degree, the tenth of Mesha.
        deep = p == "sun" and 9 <= longitudes[p] < 10
        yield Reading(f"{p}.sign.{sign}" + (".deep" if deep else ""), (p,), standing(p, sign))
    for a, b in combinations(SEVEN, 2):
        if signs[a] == signs[b]:
            yield Reading(f"{a}.with.{b}", (a, b))
    if lagna is not None:
        yield from _houses(Signs(lagna, signs))


T = TypeVar("T")


def readings(
    span: Sequence[tuple[int | None, dict[str, float]]], lost: frozenset[str] = frozenset()
) -> Readings:
    """`span` holds the rising sign and longitudes: the stated moment first, then the rest of the span."""
    each = [frozenset(_found(*moment)) for moment in span]
    distinct = dict.fromkeys(r for moment in span for r in _found(*moment))

    def weigh(r: Reading) -> Reading:
        sure = replace(r, certain=all(r in found for found in each))
        if ".house." not in r.rule or r.standing is None:
            return sure
        good, hard = SHARES["fallen" if r.planets[0] in lost else r.standing]
        return replace(sure, good=good, hard=hard)

    def settled(of: Callable[[int, dict[str, float]], T]) -> T | None:
        """The value, if the birth time leaves only one."""
        values = [None if lagna is None else of(lagna, where) for lagna, where in span]
        return values[0] if all(v == values[0] for v in values) else None

    def node(name: str) -> Node | None:
        def at(lagna: int, where: dict[str, float]) -> Node:
            sign = zodiac.sign(where[name])
            return Node(zodiac.house(sign, lagna), tuple(p for p in SEVEN if zodiac.sign(where[p]) == sign))

        return settled(at)

    def owner(planet: str) -> Lordship | None:
        return settled(lambda lagna, _: lordship(planet, lagna))

    kinds = {p: [dasha_kind(p, where[p]) for _, where in span] for p in SEVEN}
    lords = {p: owner(p) for p in SEVEN}
    nodes = {name: node(name) for name in NODES}
    return Readings(
        rules_version=RULES_VERSION,
        found=tuple(weigh(r) for r in distinct),
        hidden=tuple(p for p in SEVEN if p in lost),
        dashas={p: DashaKind(k[0], len(set(k)) == 1) for p, k in kinds.items()},
        lords={p: v for p, v in lords.items() if v},
        nodes={p: v for p, v in nodes.items() if v},
    )
