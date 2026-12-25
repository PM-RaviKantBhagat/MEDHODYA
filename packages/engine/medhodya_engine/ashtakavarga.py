"""Ashtakavarga: how many of eight references favour each sign, by Brihat Jataka chapter 9.

Passages and open questions: docs/RULE_SOURCES.md. The Trikona and Ekadhipatya reductions are not applied.
"""

from dataclasses import dataclass

from medhodya_engine.yogas import SEVEN, Signs
from medhodya_engine.zodiac import house

RULES_VERSION = "ashtakavarga-2026.1"  # change the rules only under a new version

REFERENCES = ("sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "lagna")
# Verses 9.1 to 9.7: the places that favour a planet, counted from each reference in the order above.
PLACES: dict[str, tuple[tuple[int, ...], ...]] = {
    "sun": (
        (1, 2, 4, 7, 8, 9, 10, 11), (3, 6, 10, 11), (1, 2, 4, 7, 8, 9, 10, 11), (3, 5, 6, 9, 10, 11, 12),
        (5, 6, 9, 11), (6, 7, 12), (1, 2, 4, 7, 8, 9, 10, 11), (3, 4, 6, 10, 11, 12),
    ),
    "moon": (
        (3, 6, 7, 8, 10, 11), (1, 3, 6, 7, 10, 11), (2, 3, 5, 6, 9, 10, 11), (1, 3, 4, 5, 7, 8, 10, 11),
        (1, 4, 7, 8, 10, 11, 12), (3, 4, 5, 7, 9, 10, 11), (3, 5, 6, 11), (3, 6, 10, 11),
    ),
    "mars": (
        (3, 5, 6, 10, 11), (3, 6, 11), (1, 2, 4, 7, 8, 10, 11), (3, 5, 6, 11),
        (6, 10, 11, 12), (6, 8, 11, 12), (1, 4, 7, 8, 9, 10, 11), (1, 3, 6, 10, 11),
    ),
    "mercury": (
        (5, 6, 9, 11, 12), (2, 4, 6, 8, 10, 11), (1, 2, 4, 7, 8, 9, 10, 11), (1, 3, 5, 6, 9, 10, 11, 12),
        (6, 8, 11, 12), (1, 2, 3, 4, 5, 8, 9, 11), (1, 2, 4, 7, 8, 9, 10, 11), (1, 2, 4, 6, 8, 10, 11),
    ),
    "jupiter": (
        (1, 2, 3, 4, 7, 8, 9, 10, 11), (2, 5, 7, 9, 11), (1, 2, 4, 7, 8, 10, 11), (1, 2, 4, 5, 6, 9, 10, 11),
        (1, 2, 3, 4, 7, 8, 10, 11), (2, 5, 6, 9, 10, 11), (3, 5, 6, 12), (1, 2, 4, 5, 6, 7, 9, 10, 11),
    ),
    "venus": (
        (8, 11, 12), (1, 2, 3, 4, 5, 8, 9, 11, 12), (3, 5, 6, 9, 11, 12), (3, 5, 6, 9, 11),
        (5, 8, 9, 10, 11), (1, 2, 3, 4, 5, 8, 9, 10, 11), (3, 4, 5, 8, 9, 10, 11), (1, 2, 3, 4, 5, 8, 9, 11),
    ),
    "saturn": (
        (1, 2, 4, 7, 8, 10, 11), (3, 6, 11), (3, 5, 6, 10, 11, 12), (6, 8, 9, 10, 11, 12),
        (5, 6, 11, 12), (6, 11, 12), (3, 5, 6, 11), (1, 3, 4, 6, 10, 11),
    ),
}  # fmt: skip


@dataclass(frozen=True)
class Ashtakavarga:
    rules_version: str
    points: dict[str, tuple[int, ...]]  # for each planet, 0 to 8 in each sign from Mesha
    totals: tuple[int, ...]  # Sarvashtakavarga: the seven added, 337 over all signs
    certain: bool  # False when other times within a rough birth time give other numbers


def _points(s: Signs) -> dict[str, tuple[int, ...]]:
    stands = {**s.planets, "lagna": s.lagna}
    return {
        planet: tuple(
            sum(
                house(sign, stands[r]) in places for r, places in zip(REFERENCES, PLACES[planet], strict=True)
            )
            for sign in range(1, 13)
        )
        for planet in SEVEN
    }


def ashtakavarga(span: list[Signs]) -> Ashtakavarga:
    """`span` holds the stated moment first. The numbers are for that moment."""
    points = _points(span[0])
    return Ashtakavarga(
        rules_version=RULES_VERSION,
        points=points,
        totals=tuple(sum(column) for column in zip(*points.values(), strict=True)),
        certain=all(s == span[0] for s in span),
    )
