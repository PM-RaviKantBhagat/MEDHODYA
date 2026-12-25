"""Yogas and Mangal Dosha, from the signs the seven planets and the Lagna stand in.

Every rule, its verse and the open questions: docs/RULE_SOURCES.md. Rahu and Ketu take no part. A yoga says
only that a pattern in a book is present. Strength, which several verses ask for, is not weighed here.
"""

from collections.abc import Iterable, Iterator
from dataclasses import dataclass

from medhodya_engine.matching import LORDS
from medhodya_engine.zodiac import house

RULES_VERSION = "yogas-2026.1"  # change the rules only under a new version

SEVEN = ("sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn")
STARRY = ("mars", "mercury", "jupiter", "venus", "saturn")
BENEFICS = ("mercury", "jupiter", "venus")
MALEFICS = ("sun", "mars", "saturn")
EXALTED = {"sun": 1, "moon": 2, "mars": 10, "mercury": 6, "jupiter": 4, "venus": 12, "saturn": 7}

KENDRA = frozenset({1, 4, 7, 10})
TRIKONA = frozenset({1, 5, 9})
UPACHAYA = frozenset({3, 6, 10, 11})
MANGAL = frozenset({1, 4, 7, 8, 12})

GREAT_PERSON = {
    "mars": "ruchaka",
    "mercury": "bhadra",
    "jupiter": "hamsa",
    "venus": "malavya",
    "saturn": "shasha",
}
ALL_IN_ONE_KIND = ("rajju", "musala", "nala")  # movable, fixed, common
BY_COUNT = ("gola", "yuga", "shula", "kedara", "pasha", "damini", "vallaki")  # 1 to 7 signs


def _run(start: int, length: int, step: int = 1) -> frozenset[int]:
    return frozenset((start - 1 + step * i) % 12 + 1 for i in range(length))


# The houses filled by all seven planets, every one of them occupied. Vajra and Yava are left out: they need
# Mercury and Venus three signs from the Sun, which cannot happen, as Brihat Jataka 12.6 itself says.
SHAPES: dict[frozenset[int], str] = {
    **{_run(h, 2, 3): "gada" for h in (1, 4, 7, 10)},
    _run(1, 2, 6): "shakata",
    _run(4, 2, 6): "vihaga",
    _run(1, 3, 4): "shringataka",
    **{_run(h, 3, 4): "hala" for h in (2, 3, 4)},
    KENDRA: "kamala",
    **{_run(h, 4, 3): "vapi" for h in (2, 3)},
    **{_run(h, 4): name for h, name in ((1, "yupa"), (4, "ishu"), (7, "shakti"), (10, "danda"))},
    **{_run(h, 7): name for h, name in ((1, "nau"), (4, "kuta"), (7, "chhatra"), (10, "chapa"))},
    **{_run(h, 7): "ardha_chandra" for h in (2, 3, 5, 6, 8, 9, 11, 12)},
    _run(2, 6, 2): "samudra",
    _run(1, 6, 2): "chakra",
}


@dataclass(frozen=True)
class Yoga:
    name: str
    planets: tuple[str, ...]  # those that form it; empty when all seven do
    exceptions: tuple[str, ...] = ()  # reasons a book gives for setting it aside
    certain: bool = True  # False when only part of the span of a rough birth time gives it


@dataclass(frozen=True)
class Yogas:
    rules_version: str
    found: tuple[Yoga, ...]


@dataclass(frozen=True)
class Signs:
    """One arrangement: the rising sign and the sign of each planet, 1 to 12."""

    lagna: int
    planets: dict[str, int]

    def house(self, planet: str) -> int:
        return house(self.planets[planet], self.lagna)

    def lord(self, number: int) -> str:
        return LORDS[(self.lagna + number - 2) % 12]

    def among(self, planets: Iterable[str], base: int, places: Iterable[int]) -> tuple[str, ...]:
        """Which of these planets stand in these places, counted from the sign `base`."""
        wanted = set(places)
        return tuple(p for p in planets if house(self.planets[p], base) in wanted)


def nabhasa(s: Signs) -> str:
    """The one Nabhasa yoga of a chart. A shape comes before Dala, Asraya and the bare count of signs."""
    houses = frozenset(s.house(p) for p in SEVEN)
    if houses in SHAPES:
        return SHAPES[houses]
    good, bad = ({s.house(p) for p in kind} & KENDRA for kind in (BENEFICS, MALEFICS))
    if len(good) == 3 and not bad:
        return "srak"
    if len(bad) == 3 and not good:
        return "sarpa"
    signs = {s.planets[p] for p in SEVEN}
    kinds = {(sign - 1) % 3 for sign in signs}
    if len(kinds) == 1 and len(signs) > 1:
        return ALL_IN_ONE_KIND[kinds.pop()]
    return BY_COUNT[len(signs) - 1]


def _great_persons(s: Signs) -> Iterator[Yoga]:
    for planet, name in GREAT_PERSON.items():
        sign = s.planets[planet]
        if s.house(planet) in KENDRA and (LORDS[sign - 1] == planet or EXALTED[planet] == sign):
            yield Yoga(name, (planet,))


def _from_moon(s: Signs) -> Iterator[Yoga]:
    moon = s.planets["moon"]
    after, before = s.among(STARRY, moon, {2}), s.among(STARRY, moon, {12})
    if after and before:
        yield Yoga("durudhura", after + before)
    elif after:
        yield Yoga("sunapha", after)
    elif before:
        yield Yoga("anapha", before)
    else:
        reasons = []
        if s.house("moon") in KENDRA:
            reasons.append("moon_in_kendra")
        if s.among(STARRY, moon, {1}):
            reasons.append("moon_joined")
        yield Yoga("kemadruma", ("moon",), tuple(reasons))
    if s.among(("jupiter",), moon, KENDRA):
        yield Yoga("gajakesari", ("jupiter", "moon"))
    if len(s.among(BENEFICS, moon, {6, 7, 8})) == 3:
        yield Yoga("adhi", BENEFICS)


def _from_sun(s: Signs) -> Iterator[Yoga]:
    sun = s.planets["sun"]
    after, before = s.among(STARRY, sun, {2}), s.among(STARRY, sun, {12})
    if after and before:
        yield Yoga("ubhayachari", after + before)
    elif after:
        yield Yoga("veshi", after)
    elif before:
        yield Yoga("voshi", before)


def _benefics(s: Signs) -> Iterator[Yoga]:
    moon = s.planets["moon"]
    tenth = tuple(p for p in BENEFICS if s.among((p,), s.lagna, {10}) or s.among((p,), moon, {10}))
    if tenth:
        yield Yoga("amala", tenth)
    if len(s.among(BENEFICS, s.lagna, UPACHAYA)) == 3:
        yield Yoga("vasumat_lagna", BENEFICS)
    if len(s.among(BENEFICS, moon, UPACHAYA)) == 3:
        yield Yoga("vasumat_moon", BENEFICS)


def _lords(s: Signs) -> Iterator[Yoga]:
    for planet in STARRY:
        owned = {h for h in range(1, 13) if s.lord(h) == planet}
        if owned & {4, 7, 10} and owned & {5, 9}:
            yield Yoga("yogakaraka", (planet,))
    ninth, tenth = s.lord(9), s.lord(10)
    # One planet ruling both is a Yogakaraka already.
    if ninth != tenth and (s.house(ninth) == 10 or s.house(tenth) == 9):
        spoiled = ninth == s.lord(8) or tenth == s.lord(11)
        yield Yoga("dharma_karma", (ninth, tenth), ("rules_8_or_11",) if spoiled else ())
    if s.house(ninth) == 2 and s.house(s.lord(2)) == 9 and s.house(s.lord(1)) in KENDRA | TRIKONA:
        yield Yoga("khadga", tuple(dict.fromkeys((ninth, s.lord(2), s.lord(1)))))


def _mangal(s: Signs) -> Iterator[Yoga]:
    if s.house("mars") in MANGAL:
        yield Yoga("mangal_dosha", ("mars",), ("saturn",) if s.house("saturn") in MANGAL else ())


def _in(s: Signs) -> dict[str, Yoga]:
    parts = (_great_persons, _lords, _from_moon, _from_sun, _benefics, _mangal)
    found = {y.name: y for part in parts for y in part(s)}
    shape = nabhasa(s)
    return {**found, shape: Yoga(shape, ())}


def yogas(span: list[Signs]) -> Yogas:
    """`span` holds the stated birth first, then every moment it could have happened in.

    A yoga that only part of the span gives is not certain. An exception counts only if it always holds.
    """
    unique = {(s.lagna, *s.planets.values()): s for s in span}  # the stated birth stays first
    every = [_in(s) for s in unique.values()]
    names = dict.fromkeys(name for found in every for name in found)
    result = []
    for name in names:
        with_it = [found[name] for found in every if name in found]
        always = tuple(e for e in with_it[0].exceptions if all(e in y.exceptions for y in with_it))
        result.append(Yoga(name, with_it[0].planets, always, len(with_it) == len(every)))
    return Yogas(RULES_VERSION, tuple(result))
