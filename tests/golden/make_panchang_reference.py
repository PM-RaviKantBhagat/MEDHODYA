"""Makes reference_panchang.json with Swiss Ephemeris. Run by a developer, never by the app or CI.

The same rules as make_reference.py: AGPL software, not shipped, only its numbers are kept.

    uv run --no-project --with pyswisseph==2.10.3.2 python tests/golden/make_panchang_reference.py EPHE_FOLDER
"""

import json
import random
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

import swisseph as swe

FLAGS = swe.FLG_SWIEPH | swe.FLG_SIDEREAL
PLACES = [("Asia/Kolkata", 28.61, 77.21, 330), ("Asia/Kolkata", 13.08, 80.27, 330),
          ("Asia/Kolkata", 26.14, 91.74, 330), ("Asia/Kolkata", 22.31, 72.14, 330),
          ("Etc/UTC", 51.5, -0.12, 0), ("Etc/GMT+8", 37.77, -122.42, -480)]  # fmt: skip


def angles(ut: float) -> dict[str, float]:
    sun = swe.calc_ut(ut, swe.SUN, FLAGS)[0][0]
    moon = swe.calc_ut(ut, swe.MOON, FLAGS)[0][0]
    return {"tithi": (moon - sun) % 360, "nakshatra": moon, "yoga": (moon + sun) % 360, "moon_sign": moon}


SIZES = {"tithi": 12.0, "nakshatra": 360 / 27, "yoga": 360 / 27, "moon_sign": 30.0}


def current(ut: float, name: str) -> tuple[int, float]:
    """The part running at this moment, and when it ends, by halving the gap."""
    size = SIZES[name]
    number = int(angles(ut)[name] // size)
    low, high = ut, ut
    while int(angles(high)[name] // size) == number:
        low, high = high, high + 0.02
    while high - low > 1e-7:
        middle = (low + high) / 2
        low, high = (middle, high) if int(angles(middle)[name] // size) == number else (low, middle)
    return number + 1, high


def crossing(ut: float, body: int, which: int, lat: float, lon: float) -> float:
    # 0 mbar and a fixed -34' would need a custom horizon; standard air gives the usual 34'.
    status, times = swe.rise_trans(ut, body, which, (lon, lat, 0), 1013.25, 10, swe.FLG_SWIEPH)
    if status != 0:
        raise SystemExit("no rising or setting")
    return times[0]


def iso(ut: float) -> str:
    y, mo, d, h, mi, s = swe.jdut1_to_utc(ut, swe.GREG_CAL)
    return (datetime(y, mo, d, h, mi) + timedelta(seconds=round(s))).isoformat()


def main() -> None:
    swe.set_ephe_path(sys.argv[1])
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    rng = random.Random(20261225)
    days = []
    for n in range(60):
        zone, lat, lon, offset = PLACES[n % len(PLACES)]
        day = date(1975, 1, 1) + timedelta(days=rng.randrange(365 * 60))
        midnight = swe.julday(day.year, day.month, day.day, -offset / 60)
        sunrise = crossing(midnight, swe.SUN, swe.CALC_RISE, lat, lon)
        found = {name: current(sunrise, name) for name in SIZES}
        days.append({
            "date": day.isoformat(), "timezone": zone, "latitude": lat, "longitude": lon,
            "sunrise": iso(sunrise), "sunset": iso(crossing(sunrise, swe.SUN, swe.CALC_SET, lat, lon)),
            "moonrise": iso(crossing(sunrise, swe.MOON, swe.CALC_RISE, lat, lon)),
            "moonset": iso(crossing(sunrise, swe.MOON, swe.CALC_SET, lat, lon)),
            **{name: {"number": number, "end": iso(end)} for name, (number, end) in found.items()},
        })  # fmt: skip
    note = f"Swiss Ephemeris {swe.version}, SWIEPH files, Lahiri. Made by make_panchang_reference.py."
    lines = ",\n".join(json.dumps(d) for d in days)
    text = f'{{"source": {json.dumps(note)},\n"days": [\n{lines}\n]}}\n'
    (Path(__file__).parent / "reference_panchang.json").write_text(text, "utf-8")


main()
