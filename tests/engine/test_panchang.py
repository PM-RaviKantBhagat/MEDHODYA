"""Panchang against Swiss Ephemeris, a printed almanac page from 1894, and lunar months that are on record."""

import json
from datetime import date, datetime, timedelta
from itertools import pairwise
from pathlib import Path

import pytest
from medhodya_engine import InvalidBirth, load_conventions
from medhodya_engine.panchang import GULIKA, RAHU, YAMAGANDA, karana_name, panchang

DAYS = json.loads((Path(__file__).parents[1] / "golden/reference_panchang.json").read_text("utf-8"))["days"]
DELHI = (28.61, 77.21, "Asia/Kolkata")


def apart(found: datetime, expected: str) -> float:
    return abs((found - datetime.fromisoformat(expected)).total_seconds())


@pytest.mark.parametrize("case", DAYS, ids=lambda c: f"{c['date']}-{c['latitude']}")
def test_against_swiss_ephemeris(case):
    p = panchang(date.fromisoformat(case["date"]), case["latitude"], case["longitude"], case["timezone"])
    # Air is modelled a little differently near the horizon, so risings get more room than Tithis.
    assert apart(p.sunrise, case["sunrise"]) < 30 and apart(p.sunset, case["sunset"]) < 30
    for name in ("moonrise", "moonset"):
        found = getattr(p, name)
        if found is None:
            assert datetime.fromisoformat(case[name]) > p.next_sunrise - timedelta(minutes=1)
        else:
            assert apart(found, case[name]) < 60, name
    for name in ("tithi", "nakshatra", "yoga", "moon_sign"):
        first = getattr(p, name)[0]
        assert first.number == case[name]["number"], name
        assert apart(first.end, case[name]["end"]) < 60, name


def test_spans_cover_the_whole_day_and_join():
    for day in (date(2026, 3, 19) + timedelta(days=n) for n in range(0, 60, 7)):
        p = panchang(day, *DELHI)
        for name, count in (
            ("tithi", 30),
            ("nakshatra", 27),
            ("yoga", 27),
            ("moon_sign", 12),
            ("sun_sign", 12),
        ):
            spans = getattr(p, name)
            assert spans[0].start <= p.sunrise < spans[0].end and spans[-1].end >= p.next_sunrise
            assert all(a.end == b.start and b.number == a.number % count + 1 for a, b in pairwise(spans))
        assert all(a.end == b.start for a, b in pairwise(p.karana))


def test_printed_almanac_of_31_august_1894():
    """The page explained in Sewell and Dikshit, The Indian Calendar, article 30.

    It was made from older tables. Article 37 says such times differ from exact ones by up to about five
    ghatikas, or two hours.
    """
    p = panchang(date(1894, 8, 31), 18.52, 73.86, "Asia/Kolkata")
    assert p.weekday == 6 and (p.month.amanta, p.month.adhika, p.month.shaka_year) == (6, False, 1816)
    ghati = lambda g, pala: p.sunrise + timedelta(minutes=24 * (g + pala / 60))  # noqa: E731
    printed = {"tithi": (1, ghati(43, 59)), "nakshatra": (11, ghati(40, 16)), "yoga": (21, ghati(31, 22)),
               "karana": (11, ghati(16, 30)), "moon_sign": (5, None)}  # fmt: skip
    for name, (number, end) in printed.items():
        first = getattr(p, name)[0]
        assert first.number == number, name
        assert end is None or abs(first.end - end) < timedelta(minutes=5 * 24), name
    assert p.karana[1].number == 1


def test_karanas_through_a_month():
    names = [karana_name(half) for half in range(1, 61)]
    assert names[0] == 11 and names[-3:] == [8, 9, 10]
    assert names[1:57] == [1, 2, 3, 4, 5, 6, 7] * 8


@pytest.mark.parametrize(
    "day, amanta, purnimanta, adhika, kshaya, shaka",
    [
        (date(2023, 8, 1), 5, 5, True, False, 1945),  # extra Shravana
        (date(2023, 8, 10), 5, 5, True, False, 1945),  # its dark half keeps the name
        (date(2023, 9, 10), 5, 6, False, False, 1945),  # dark half of the regular Shravana
        (date(2026, 3, 20), 1, 1, False, False, 1948),  # Chaitra, the new year
        (date(2026, 3, 19), 12, 1, False, False, 1947),  # new moon falls just after this sunrise
        (date(1983, 2, 1), 10, 12, False, True, 1904),  # a month dropped
        (date(2026, 1, 5), 10, 11, False, False, 1947),
    ],
)
def test_lunar_months(day, amanta, purnimanta, adhika, kshaya, shaka):
    m = panchang(day, *DELHI).month
    assert (m.amanta, m.purnimanta, m.adhika, m.kshaya) == (amanta, purnimanta, adhika, kshaya)
    assert (m.shaka_year, m.vikram_year) == (shaka, shaka + 135)


def test_parts_of_the_day():
    """Venkata Rao, 1899, prints these hours for a day from 6 to 6."""
    rahu = ["16:30", "07:30", "15:00", "12:00", "13:30", "10:30", "09:00"]
    gulika = ["15:00", "13:30", "12:00", "10:30", "09:00", "07:30", "06:00"]
    start = lambda part: f"{(360 + 90 * (part - 1)) // 60:02}:{(360 + 90 * (part - 1)) % 60:02}"  # noqa: E731
    assert [start(p) for p in RAHU] == rahu and [start(p) for p in GULIKA] == gulika
    # Parashara: the eighths go to the lords of the days in turn, from the lord of the day; Jupiter's is fifth.
    assert [(4 - d) % 7 + 1 for d in range(7)] == list(YAMAGANDA)
    p = panchang(date(2026, 12, 25), *DELHI)
    assert p.weekday == 6
    assert p.rahu_kaal.start - p.sunrise == (p.sunset - p.sunrise) / 8 * 3


def test_places_and_days_it_cannot_answer():
    for args, code in (((date(2026, 6, 21), 65.9, 25.0, "Europe/Helsinki"), "no_sunrise"),
                       ((date(2026, 6, 21), 70.0, 25.0, "Europe/Oslo"), "polar_latitude"),
                       ((date(1700, 1, 1), *DELHI), "date_out_of_range"),
                       ((date(2026, 1, 1), 28.0, 77.0, "Nowhere/Here"), "timezone_unknown")):  # fmt: skip
        with pytest.raises(InvalidBirth) as problem:
            panchang(*args)
        assert problem.value.code == code
    with pytest.raises(ValueError, match="before the Panchang"):
        panchang(date(2026, 1, 1), *DELHI, load_conventions("2026.2"))
