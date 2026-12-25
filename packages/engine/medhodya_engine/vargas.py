"""The divisional charts beyond D9 and D10, by Brihat Parashara Hora Shastra 3.55 to 3.90. Signs only.

Passages and open questions: docs/RULE_SOURCES.md. D40 and D45 are in the same chapter, but their two pages
cannot be read in the computer text, so they are not calculated.
"""

from dataclasses import dataclass
from datetime import timedelta

from medhodya_engine import zodiac
from medhodya_engine.astronomy import PLANETS, observe
from medhodya_engine.birth import BirthInput, resolve
from medhodya_engine.chart import sample
from medhodya_engine.conventions import Conventions, load_conventions
from medhodya_engine.shadbala import division_lords

RULES_VERSION = "vargas-2026.1"  # change the rules only under a new version

DIVISIONS = (2, 3, 4, 7, 12, 16, 20, 24, 27, 60)
UNSOURCED = (40, 45)
# A time written to the minute may be this far out.
CLOCK_ROUNDING = timedelta(seconds=30)


@dataclass(frozen=True)
class Varga:
    ascendant: int  # signs, 1 (Mesha) to 12 (Meena)
    planets: dict[str, int]
    sensitive: bool  # half a minute earlier or later would change a place


@dataclass(frozen=True)
class Trimsamsa:
    """D30. The book names the ruling planet of each part and no sign, so there is no chart to draw."""

    ascendant: str
    planets: dict[str, str]
    sensitive: bool


@dataclass(frozen=True)
class Vargas:
    rules_version: str
    convention_version: str
    charts: dict[int, Varga]
    trimsamsa: Trimsamsa | None
    withheld: tuple[int, ...]  # the birth time is not known closely enough for these


def varga_sign(longitude: float, division: int) -> int:
    """The sign a longitude falls in when each sign is cut into `division` equal parts."""
    if division not in DIVISIONS:
        raise ValueError(f"no sourced rule for D{division}")
    # Parts are counted round the whole circle, so an exact edge stays exact.
    before, part = divmod(zodiac.part(longitude, 12 * division), division)
    s = before + 1
    odd = s % 2 == 1
    kind = before % 3  # movable, fixed, dual
    step = 1
    if division == 2:
        return 5 if odd == (part == 0) else 4  # the Sun's sign or the Moon's
    if division == 3:
        first, step = s, 4
    elif division == 4:
        first, step = s, 3
    elif division == 7:
        first = s if odd else s + 6
    elif division == 16:
        first = (1, 5, 9)[kind]
    elif division == 20:
        first = (1, 9, 5)[kind]
    elif division == 24:
        first = 5 if odd else 4
    elif division == 27:
        first = (1, 4, 7, 10)[before % 4]
    else:  # 12 and 60
        first = s
    return (first + step * part - 1) % 12 + 1


def trimsamsa_ruler(longitude: float) -> str:
    return division_lords(longitude)[6]


def vargas(birth: BirthInput, conventions: Conventions | None = None) -> Vargas:
    """Every sourced division whose Lagna and planets all stay put over the span the birth could be in."""
    rules = conventions or load_conventions()
    everything = tuple(sorted((*DIVISIONS, 30)))
    if birth.local_time is None:
        return Vargas(RULES_VERSION, rules.version, {}, None, everything)
    moment = resolve(birth)
    moments = sample(moment.utc, moment.earliest, moment.latest, timedelta(minutes=1))
    nudged = [moment.earliest - CLOCK_ROUNDING, moment.latest + CLOCK_ROUNDING]
    sky = observe([*moments, *nudged], birth.latitude, birth.longitude, rules)
    # One row per moment: the Lagna, then the planets.
    rows = [
        [float(sky.ascendant[i]), *(float(sky.longitudes[p][i]) for p in PLANETS)]
        for i in range(len(moments) + len(nudged))
    ]

    charts: dict[int, Varga] = {}
    trimsamsa = None
    withheld = []
    for division in everything:
        if division == 30:
            rulers = [[trimsamsa_ruler(x) for x in row] for row in rows]
            settled, sensitive = _settled(rulers, len(moments))
            if settled:
                trimsamsa = Trimsamsa(rulers[0][0], dict(zip(PLANETS, rulers[0][1:], strict=True)), sensitive)
        else:
            signs = [[varga_sign(x, division) for x in row] for row in rows]
            settled, sensitive = _settled(signs, len(moments))
            if settled:
                charts[division] = Varga(
                    signs[0][0], dict(zip(PLANETS, signs[0][1:], strict=True)), sensitive
                )
        if not settled:
            withheld.append(division)
    return Vargas(RULES_VERSION, rules.version, charts, trimsamsa, tuple(withheld))


def _settled[T](rows: list[list[T]], stated: int) -> tuple[bool, bool]:
    """Whether the stated span agrees with itself, and whether the moments just outside it differ."""
    return all(r == rows[0] for r in rows[:stated]), any(r != rows[0] for r in rows[stated:])
