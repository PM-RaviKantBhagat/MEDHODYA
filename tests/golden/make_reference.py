"""Makes reference_charts.json with Swiss Ephemeris. Run by a developer, never by the app or CI.

Swiss Ephemeris is AGPL software, so it is not a dependency of this project and nothing here ships it.
Only the numbers it produced are kept. It shares no code with our engine and uses its own planet files.

    uv run --no-project --with pyswisseph==2.10.3.2 python tests/golden/make_reference.py EPHE_FOLDER

EPHE_FOLDER holds sepl_18.se1 and semo_18.se1. All birth details are invented.
"""

import json
import random
import sys
from fractions import Fraction
from pathlib import Path

import swisseph as swe

FLAGS = swe.FLG_SWIEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED
BODIES = {
    "sun": swe.SUN, "moon": swe.MOON, "mars": swe.MARS, "mercury": swe.MERCURY, "jupiter": swe.JUPITER,
    "venus": swe.VENUS, "saturn": swe.SATURN, "rahu": swe.MEAN_NODE, "rahu_true": swe.TRUE_NODE,
}  # fmt: skip


def navamsa(lon: Fraction) -> int:
    """The textbook rule: movable signs count from themselves, fixed from the ninth, dual from the fifth."""
    s, part = int(lon // 30), int(lon % 30 // Fraction(10, 3))
    return (s + (0, 8, 4)[s % 3] + part) % 12 + 1


def dashamsa(lon: Fraction) -> int:
    s, part = int(lon // 30), int(lon % 30 // 3)
    return (s + (0, 8)[s % 2] + part) % 12 + 1


def derived(longitude: float) -> dict[str, int]:
    lon = Fraction(longitude)
    return {
        "sign": int(lon // 30) + 1,
        "nakshatra": int(lon // Fraction(40, 3)) + 1,
        "pada": int(lon % Fraction(40, 3) // Fraction(10, 3)) + 1,
        "d9": navamsa(lon),
        "d10": dashamsa(lon),
    }


def moment(rng: random.Random, first: int, last: int) -> list[int]:
    return [
        rng.randint(first, last),
        rng.randint(1, 12),
        rng.randint(1, 28),
        rng.randint(0, 23),
        rng.randint(0, 59),
    ]


def cases() -> list[tuple[str, list[int], float, float]]:
    rng = random.Random(20261225)
    india = lambda: (round(rng.uniform(8.1, 35.0), 4), round(rng.uniform(68.5, 97.0), 4))  # noqa: E731
    anywhere = lambda: (round(rng.uniform(-55, 60), 4), round(rng.uniform(-180, 180), 4))  # noqa: E731
    north = lambda: (round(rng.uniform(60, 66), 4), round(rng.uniform(-150, 40), 4))  # noqa: E731
    plan = [("india", 120, (1900, 2025), india), ("world", 40, (1900, 2025), anywhere),
            ("far_north", 15, (1900, 2025), north), ("nineteenth_century", 25, (1801, 1899), india)]  # fmt: skip
    return [(kind, moment(rng, *years), *place()) for kind, n, years, place in plan for _ in range(n)]


def main() -> None:
    swe.set_ephe_path(sys.argv[1])
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    charts = []
    for kind, (y, mo, d, h, mi), lat, lon in cases():
        if y < 1972:  # before leap seconds, civil time is taken as UT1
            ut = swe.julday(y, mo, d, h + mi / 60)
            tt = ut + swe.deltat(ut)
        else:
            tt, ut = swe.utc_to_jd(y, mo, d, h, mi, 0, swe.GREG_CAL)
        planets = {}
        for name, body in BODIES.items():
            values, used = swe.calc(tt, body, FLAGS)
            if body not in (swe.MEAN_NODE,) and not used & swe.FLG_SWIEPH:
                raise SystemExit(f"{name}: the Swiss planet files were not used")
            planets[name] = {
                "longitude": round(values[0], 7),
                "speed": round(values[3], 7),
                **derived(values[0]),
            }
        ascendant = swe.houses_ex(ut, lat, lon, b"W", FLAGS)[1][0]
        charts.append({
            "kind": kind, "utc": f"{y:04}-{mo:02}-{d:02}T{h:02}:{mi:02}:00", "latitude": lat, "longitude": lon,
            "ascendant": {"longitude": round(ascendant, 7), **derived(ascendant)}, "planets": planets,
        })  # fmt: skip
    note = f"Swiss Ephemeris {swe.version}, SWIEPH files, Lahiri. Invented births. Made by make_reference.py."
    lines = ",\n".join(json.dumps(c) for c in charts)
    text = f'{{"source": {json.dumps(note)},\n"charts": [\n{lines}\n]}}\n'
    (Path(__file__).parent / "reference_charts.json").write_text(text, "utf-8")


main()
