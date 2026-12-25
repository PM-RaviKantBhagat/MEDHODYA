"""Where wealth and work come from, by Brihat Jataka chapter 10.

Passages and open questions: docs/RULE_SOURCES.md. The answer names planets only. Strength, which
verse 4 asks for, is not weighed.
"""

from collections.abc import Iterator
from dataclasses import dataclass, replace

from medhodya_engine.matching import ENEMIES, FRIENDS, LORDS
from medhodya_engine.yogas import BENEFICS, EXALTED, SEVEN, Signs

RULES_VERSION = "career-2026.1"  # change the rules only under a new version


@dataclass(frozen=True)
class Source:
    """One planet the chapter points to.

    kind: "tenth" when it stands in the 10th; "navamsa" when it rules the Navamsa of the lord of the 10th.
    """

    kind: str
    counted_from: str  # lagna, moon or sun
    planet: str
    standing: str  # the sign it stands in at birth: own, friend, enemy or neutral
    sun_exalted: bool = False
    certain: bool = True  # False when only part of the span of a rough birth time gives it


@dataclass(frozen=True)
class Career:
    rules_version: str
    sources: tuple[Source, ...]
    many_ways: bool  # Mercury, Jupiter and Venus all in 11, 1 or 2, throughout the span


def _source(s: Signs, kind: str, counted_from: str, planet: str) -> Source:
    lord = LORDS[s.planets[planet] - 1]
    if lord == planet:
        standing = "own"
    else:
        standing = "friend" if lord in FRIENDS[planet] else "enemy" if lord in ENEMIES[planet] else "neutral"
    return Source(
        kind, counted_from, planet, standing, planet == "sun" and s.planets["sun"] == EXALTED["sun"]
    )


def sources(s: Signs, navamsa: dict[str, int]) -> Iterator[Source]:
    """Verse 1. `navamsa` holds the D9 sign of each planet."""
    from_lagna_or_moon = {"lagna": s.lagna, "moon": s.planets["moon"]}
    tenth = [(name, p) for name, base in from_lagna_or_moon.items() for p in s.among(SEVEN, base, {10})]
    if tenth:
        yield from (_source(s, "tenth", name, p) for name, p in tenth)
        return
    for name, base in {**from_lagna_or_moon, "sun": s.planets["sun"]}.items():
        lord = LORDS[(base + 8) % 12]  # of the 10th sign from `base`
        yield _source(s, "navamsa", name, LORDS[navamsa[lord] - 1])


def career(span: list[tuple[Signs, dict[str, int]]]) -> Career:
    """`span` holds the stated moment first. A source counts as certain only if it holds throughout."""
    each = [tuple(sources(s, d9)) for s, d9 in span]
    distinct = dict.fromkeys(x for found in each for x in found)
    return Career(
        rules_version=RULES_VERSION,
        sources=tuple(replace(x, certain=all(x in found for found in each)) for x in distinct),
        many_ways=all(len(s.among(BENEFICS, s.lagna, {11, 1, 2})) == len(BENEFICS) for s, _ in span),
    )
