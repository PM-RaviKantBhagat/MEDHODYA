"""Muhurat times, checked again one by one against the Panchang of their day and against single passages."""

from datetime import date, datetime, timedelta

import numpy as np
import pytest
from medhodya_engine import InvalidBirth, astronomy, load_conventions
from medhodya_engine.muhurat import (
    BAD_SIXTEENTHS,
    FIERCE,
    FIXED,
    GENTLE,
    MOST_DAYS,
    MOVING,
    OCCASIONS,
    QUICK,
    SHORTEST,
    VEDHA,
    hidden,
    muhurat,
)
from medhodya_engine.panchang import panchang

DELHI = (28.61, 77.21, "Asia/Kolkata")
START = date(2027, 1, 15)
SECOND = timedelta(seconds=2)  # rounding, and the search starting from another day


@pytest.mark.parametrize("occasion", OCCASIONS)
def test_every_time_passes_when_its_day_is_worked_out_alone(occasion):
    rule = OCCASIONS[occasion]
    found = muhurat(occasion, START, 60, *DELHI)
    assert found.days
    for day in found.days:
        p = panchang(day.date, *DELHI)
        assert day.weekday == p.weekday
        assert max(abs(day.sunrise - p.sunrise), abs(day.sunset - p.sunset)) <= SECOND
        assert day.weekday in rule.weekdays
        last = p.next_sunrise if rule.at_night else p.sunset
        previous = p.sunrise - SECOND
        for t in day.times:
            assert previous <= t.start and t.end <= last + SECOND and t.end - t.start >= SHORTEST
            previous = t.end

            def during(spans, t=t):
                return [s for s in spans if s.start < t.end - SECOND and s.end > t.start + SECOND]

            assert [s.number for s in during(p.tithi)] == [t.tithi]
            assert [s.number for s in during(p.nakshatra)] == [t.nakshatra]
            assert t.nakshatra in rule.nakshatras and (t.tithi - 1) % 15 + 1 in rule.tithis
            assert not {17, 27} & {s.number for s in during(p.yoga)}
            assert 7 not in {s.number for s in during(p.karana)}
            if rule.sun_signs:
                assert {s.number for s in during(p.sun_sign)} <= rule.sun_signs
            for y in during(p.yoga):
                if y.number == 19:  # only the second half of Parigha
                    assert t.start >= y.start + (y.end - y.start) / 2 - SECOND
            for n in BAD_SIXTEENTHS[day.weekday - 1]:
                piece = (p.sunset - p.sunrise) / 16
                assert (
                    t.end <= p.sunrise + piece * (n - 1) + SECOND or t.start >= p.sunrise + piece * n - SECOND
                )


def test_the_tables_agree_with_each_other():
    """The five classes hold every Nakshatra but Vishakha, Krittika and the four harsh ones, each once."""
    classes = [FIXED, MOVING, FIERCE, QUICK, GENTLE]
    assert sum(map(len, classes)) == len(frozenset().union(*classes)) == 27 - 2 - 4
    # Verse 1.37 gives four of the sixteenths by counting from the day's own planet; 1.38 lists them all.
    for day, listed in enumerate(BAD_SIXTEENTHS):
        counted = {2 * ((planet - day) % 7 + 1) for planet in (6, 3, 4, 2)}  # Saturn, Mercury, Jupiter, Mars
        assert counted <= set(listed)
    assert OCCASIONS["marriage"].nakshatras == set(VEDHA) | {4}


def test_adhika_month_is_closed_for_marriage_but_not_for_naming():
    # Adhika Jyeshtha of 2026 runs from 17 May to 15 June.
    found = muhurat("marriage", date(2026, 5, 10), 45, *DELHI)
    closed = {(c.reason, c.first, c.last) for c in found.closed}
    assert ("adhika", date(2026, 5, 17), date(2026, 6, 15)) in closed
    assert not [d for d in found.days if date(2026, 5, 18) <= d.date <= date(2026, 6, 14)]
    naming = muhurat("naming", date(2026, 5, 10), 45, *DELHI)
    assert not naming.closed and [d for d in naming.days if date(2026, 5, 18) <= d.date <= date(2026, 6, 14)]


def test_house_entry_keeps_to_its_months():
    found = muhurat("griha_pravesh", date(2027, 7, 1), MOST_DAYS, *DELHI)
    assert not [d for d in found.days if d.date > date(2027, 7, 17)]
    assert max(c.last for c in found.closed) == date(2027, 9, 30)
    for day in muhurat("griha_pravesh", START, 90, *DELHI).days:
        assert all(t.tithi <= 25 for t in day.times)  # the dark half only as far as its tenth


def test_jupiter_and_venus_are_hidden_around_their_meeting_with_the_sun():
    first = datetime(2025, 1, 1)
    tt = np.arange(900) + float(astronomy.times([first]).tt[0])
    for planet, meetings in {"jupiter": 2, "venus": 3}.items():
        where = astronomy.longitudes(astronomy.at_tt(tt), load_conventions(), ("sun", planet))
        apart = (where[planet] - where["sun"] + 180) % 360 - 180
        meets = [i for i in range(1, 900) if apart[i - 1] * apart[i] < 0 and abs(apart[i]) < 90]
        shut = hidden(planet, tt, 28.61)
        runs = int(np.sum(shut[1:] & ~shut[:-1]))
        assert len(meets) == runs == meetings
        assert all(shut[i] for i in meets)
        if planet == "jupiter":  # Venus can pass far enough north of the Sun to be seen while beside it
            assert np.all(np.abs(apart[~shut]) > 8)
        assert not shut[np.abs(apart) > 35].any()


def test_an_old_and_a_young_venus():
    """Around the meeting of 24 October 2026 Venus sets in the west and rises in the east."""
    tt = np.arange(60) + float(astronomy.times([datetime(2026, 9, 25)]).tt[0])
    shut = hidden("venus", tt, 28.61)
    ends = [i for i in range(1, 60) if shut[i] != shut[i - 1]]
    assert len(ends) == 2 and shut[29]
    # Five days old and three young, on top of about eight degrees either side.
    assert 20 <= ends[1] - ends[0] <= 32


@pytest.mark.parametrize(
    "first, place, code",
    [
        (date(2100, 12, 1), DELHI, "date_out_of_range"),
        (date(1799, 12, 31), DELHI, "date_out_of_range"),
        (START, (70, 25, "Europe/Helsinki"), "polar_latitude"),
        (date(2026, 6, 1), (65.9, 25, "Europe/Helsinki"), "no_sunrise"),
    ],
)
def test_ranges_it_cannot_answer(first, place, code):
    with pytest.raises(InvalidBirth) as problem:
        muhurat("shop", first, 60, *place)
    assert problem.value.code == code


def test_joining_two_ranges_gives_the_same_days():
    whole = muhurat("shop", START, 60, *DELHI).days
    parts = [d for n in (0, 30) for d in muhurat("shop", START + timedelta(days=n), 30, *DELHI).days]
    assert [d.date for d in whole] == [d.date for d in parts]
    for a, b in zip(whole, parts, strict=True):
        for x, y in zip(a.times, b.times, strict=True):
            assert (x.tithi, x.nakshatra) == (y.tithi, y.nakshatra)
            assert abs(x.start - y.start) <= timedelta(seconds=2) >= abs(x.end - y.end)
