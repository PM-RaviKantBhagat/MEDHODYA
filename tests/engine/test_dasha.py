"""Vimshottari Dasha against a second calculation written differently, and when the birth time is not certain."""

import json
from datetime import date, datetime, time, timedelta
from fractions import Fraction
from itertools import pairwise
from pathlib import Path

import pytest
from medhodya_engine import BirthInput, calculate, load_conventions
from medhodya_engine.dasha import Period, vimshottari

REFERENCE = json.loads((Path(__file__).parents[1] / "golden/reference_charts.json").read_text("utf-8"))[
    "charts"
]
YEAR = Fraction(1461, 4)  # 365.25 days
# As the Sanskrit sources give it: counted from Krittika, in groups of nine (docs/RULE_SOURCES.md).
FROM_KRITTIKA = [("sun", 6), ("moon", 10), ("mars", 7), ("rahu", 18), ("jupiter", 16), ("saturn", 19),
                 ("mercury", 17), ("ketu", 7), ("venus", 20)]  # fmt: skip
SOMEONE = {"birth_date": date(1990, 5, 17), "latitude": 18.52, "longitude": 73.86, "timezone": "Asia/Kolkata"}


def by_hand(moon: float, birth: datetime) -> list[tuple[str, datetime, datetime]]:
    """Arcminutes of the Moon divided by 800, as in Brihat Parashara Hora Shastra."""
    minutes = Fraction(moon) * 60
    star, rest = int(minutes // 800), minutes % 800
    turn = (star - 2) % 9
    days = lambda years: timedelta(seconds=float(years * YEAR * 86400))  # noqa: E731
    order = FROM_KRITTIKA[turn:] + FROM_KRITTIKA[:turn]
    left = Fraction(order[0][1]) * (800 - rest) / 800
    end, periods = left, [(order[0][0], left - order[0][1], left)]
    for lord, years in order[1:]:
        periods.append((lord, end, end + years))
        end += years
    return [(lord, birth + days(a), birth + days(b)) for lord, a, b in periods]


@pytest.mark.parametrize("case", REFERENCE, ids=lambda c: f"{c['kind']}-{c['utc']}")
def test_main_periods_match_a_second_calculation(case):
    birth = datetime.fromisoformat(case["utc"])
    moon = case["planets"]["moon"]["longitude"]
    found = vimshottari([birth], [moon], 365.25).periods
    for period, (lord, start, end) in zip(found, by_hand(moon, birth), strict=True):
        assert period.lord == lord
        assert max(abs(period.start - start), abs(period.end - end)) < timedelta(minutes=1)
    # The whole path, with our own Moon: three arcseconds of it move a Venus period by under half a day.
    chart = calculate(BirthInput(birth.date(), case["latitude"], case["longitude"], "Etc/UTC", birth.time()))
    assert [p.lord for p in chart.dasha.periods] == [p.lord for p in found]
    assert abs(chart.dasha.periods[0].start - found[0].start) < timedelta(hours=12)


def check(periods: tuple[Period, ...], start: datetime, end: datetime, birth: datetime) -> None:
    second = timedelta(seconds=1)
    assert periods[0].start <= birth or abs(periods[0].start - start) < second
    assert abs(periods[-1].end - end) < second and all(p.end > birth for p in periods)
    assert all(abs(a.end - b.start) < second for a, b in pairwise(periods))
    for p in periods:
        if p.periods:
            check(p.periods, p.start, p.end, birth)
            if p.start >= birth:
                assert len(p.periods) == 9 and p.periods[0].lord == p.lord


def test_periods_join_with_no_gap_at_every_level():
    for moon in (0.0, 13.3333, 13.3334, 40.0, 199.99, 359.9999):
        birth = datetime(1990, 5, 17, 1)
        dasha = vimshottari([birth], [moon], 365.25)
        first, last = dasha.periods[0], dasha.periods[-1]
        assert first.start <= birth < first.end
        assert last.end - first.start == timedelta(days=120 * 365.25)
        check(dasha.periods, first.start, last.end, birth)
        assert dasha.periods[1].periods[0].periods and not dasha.periods[1].periods[0].periods[0].periods


def test_part_of_a_period_follows_the_product_rule():
    """Years of the two lords multiplied and divided by 120: Venus in Venus is 3 years and 4 months."""
    dasha = vimshottari([datetime(1990, 1, 1)], [0.0], 365.25)
    venus = dasha.periods[1]
    assert venus.lord == "venus" == venus.periods[0].lord
    assert (venus.periods[0].end - venus.start) / timedelta(days=365.25) == pytest.approx(20 * 20 / 120)


def test_rough_time_says_how_far_dates_can_move():
    at = lambda t, **k: calculate(BirthInput(**SOMEONE, local_time=t, **k)).dasha  # noqa: E731
    exact, about = at(time(6, 30)), at(time(6, 30), accuracy="approximate", uncertainty_minutes=15)
    assert exact.shift_days == 0 and exact.periods == about.periods
    moved = max(abs(at(time(6, m)).periods[0].start - exact.periods[0].start) for m in (15, 45))
    assert timedelta(days=about.shift_days) == pytest.approx(moved, abs=timedelta(seconds=1))


def test_no_dates_when_the_time_does_not_settle_them():
    assert calculate(BirthInput(**SOMEONE, accuracy="unknown")).dasha is None
    birth = datetime(1990, 5, 17)
    around = [birth, birth - timedelta(hours=1), birth + timedelta(hours=1)]
    assert vimshottari(around, [13.4, 12.8, 14.0], 365.25) is None


def test_first_released_settings_are_unchanged():
    first = load_conventions("2026.1")
    assert first.dasha_year_days is None
    assert calculate(BirthInput(**SOMEONE, local_time=time(6, 30)), first).dasha is None
