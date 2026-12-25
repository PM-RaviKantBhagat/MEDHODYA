"""Shadbala against the worked example printed in the book's commentary, and against hand counts."""

from datetime import date, time

import numpy as np
import pytest
from medhodya_engine import BirthInput, astronomy, calculate, load_conventions
from medhodya_engine import shadbala as sb
from medhodya_engine.yogas import SEVEN

SOMEONE = {"birth_date": date(1990, 5, 17), "latitude": 18.52, "longitude": 73.86, "timezone": "Asia/Kolkata"}


def at(signs: int, degrees: int = 0, minutes: float = 0, seconds: float = 0) -> float:
    """The book writes longitudes as completed signs, degrees, minutes and seconds."""
    return signs * 30 + degrees + minutes / 60 + seconds / 3600


def near(value: float, minutes_and_seconds: tuple[int, int]) -> bool:
    return abs(value - minutes_and_seconds[0] - minutes_and_seconds[1] / 60) < 0.03


def test_the_books_worked_example():
    """Pages 39 to 60: a birth on Thursday 15 February 1844, with the Sun at 10 signs 4 deg 14'."""
    sun, moon = at(10, 4, 14), at(8, 25, 29)
    assert near(sb.exaltation("sun", sun), (38, 4))
    assert near(sb.direction("sun", sun, 0, at(9, 1, 19)), (49, 1))
    # True noon is 5 ghatis 38 palas away; a ghati is 6 degrees of the sky's turning.
    from_noon = (5 + 38 / 60) * 6
    assert near(sb.day_or_night("sun", from_noon), (48, 44))
    assert near(sb.day_or_night("moon", from_noon), (11, 16))
    assert near(sb.fortnight("moon", sun, moon), (12, 55))
    assert near(sb.fortnight("sun", sun, moon), (47, 5))
    assert near(sb.course("sun", sun + at(0, 22, 1)), (27, 15))
    assert sb.day_lords(date(1844, 2, 15)) == ("saturn", "sun", "jupiter")
    assert sb.hour_lord("jupiter", sun, at(0, 6, 3, 42)) == "mercury"


@pytest.mark.parametrize(
    ("planet", "start", "end", "expected"),
    [
        ("moon", at(3, 5, 2, 1), at(9, 7, 5, 43), (58, 58)),
        ("moon", at(3, 5, 2, 1), at(8, 7, 5, 43), (4, 7)),
        ("moon", at(3, 5, 2, 1), at(7, 7, 5, 43), (27, 56)),
        ("moon", at(3, 5, 2, 1), at(6, 7, 5, 43), (43, 58)),
        ("moon", at(3, 5, 2, 1), at(5, 7, 5, 43), (17, 4)),
        ("moon", 0, at(1, 8, 37, 6), (4, 19)),
        ("saturn", at(9, 8, 17), at(11, 7, 14), (59, 29)),
    ],
)
def test_the_books_aspects(planet, start, end, expected):
    assert near(sb.aspect(planet, start, end), expected)


def test_full_aspects_and_none():
    assert all(sb.aspect(p, 0, 180) == 60 for p in SEVEN)
    assert [sb.aspect("saturn", 0, x) for x in (60, 270)] == [60, 60]
    assert [sb.aspect("jupiter", 0, x) for x in (120, 240)] == [60, 60]
    assert [sb.aspect("mars", 0, x) for x in (90, 210)] == [60, 60]
    assert all(sb.aspect("sun", 0, x) == 0 for x in (0, 15, 30, 150, 300, 345))


def test_divisions():
    # 1 deg of Mesha, then of Vrishabha, by the verses of the earlier part, chapter 3.
    assert sb.division_lords(1) == ("mars", "sun", "mars", "mars", "mars", "mars", "mars")
    assert sb.division_lords(31) == ("venus", "moon", "venus", "mars", "saturn", "venus", "venus")
    # 29 deg: the last part of each. Dhanu is the ninth from Mesha, Tula the seventh.
    assert sb.division_lords(29) == ("mars", "moon", "jupiter", "venus", "jupiter", "jupiter", "venus")
    assert sb.division_lords(59) == ("venus", "sun", "saturn", "venus", "mercury", "mars", "mars")


def test_friendship_and_moolatrikona():
    signs = dict.fromkeys(SEVEN, 1) | {"moon": 2, "saturn": 2, "mercury": 7}
    assert sb.relation("sun", "moon", signs) == 2  # friend by nature, and in the second
    assert sb.relation("sun", "mars", signs) == 0  # friend by nature, but in the same sign
    assert sb.relation("sun", "saturn", signs) == 0
    assert sb.relation("sun", "venus", signs) == -2
    assert sb.relation("sun", "mercury", signs) == -1
    longitudes = dict.fromkeys(SEVEN, 0.0)
    before = sb.seven_divisions("sun", longitudes | {"sun": 139.99})
    after = sb.seven_divisions("sun", longitudes | {"sun": 140.01})
    assert sb.division_lords(139.99)[0] == "sun" and before != after


def test_course_through_the_year():
    assert [round(sb.course("sun", x)) for x in (0, 90, 180, 270)] == [60, 120, 60, 0]
    assert [round(sb.course("mars", x)) for x in (0, 90, 180, 270)] == [30, 60, 30, 0]
    assert [round(sb.course("saturn", x)) for x in (0, 90, 180, 270)] == [30, 0, 30, 60]
    assert [round(sb.course("mercury", x)) for x in (0, 90, 180, 270)] == [30, 60, 30, 60]


def test_mean_longitudes_are_the_average_of_the_true_ones():
    """Seen from the Sun over many turns, a planet runs as often ahead of its mean place as behind it."""
    rules = load_conventions()
    tt = np.linspace(2451545 - 80000, 2451545 + 80000, 4000)
    t, eph = astronomy.at_tt(tt), astronomy._ephemeris()
    mean = astronomy.mean_longitudes(tt, rules)
    for planet in ("mercury", "venus", "mars", "jupiter", "saturn"):
        seen = (eph[astronomy._TARGETS[planet]] - eph["sun"]).at(t)
        true = seen.frame_latlon(astronomy.ecliptic_frame)[1].degrees - astronomy.ayanamsa(tt, rules)
        ahead = (true - mean[planet] + 180) % 360 - 180
        assert abs(ahead.mean()) < 0.5, planet
        assert abs(ahead).max() < 25, planet


def test_motion_is_greatest_when_retrograde():
    for planet, opposite in (("mars", date(2003, 8, 28)), ("jupiter", date(2023, 11, 3))):
        chart = calculate(BirthInput(**(SOMEONE | {"birth_date": opposite}), local_time=time(12)))
        assert chart.planets[planet].retrograde and chart.shadbala.planets[planet].motion > 55


def test_a_whole_chart():
    found = calculate(BirthInput(**SOMEONE, local_time=time(6, 30))).shadbala
    assert found.certain and set(found.planets) == set(SEVEN)
    for s in found.planets.values():
        parts = (s.place, s.direction, s.time, s.course, s.motion, s.natural, s.aspect)
        assert s.total == pytest.approx(sum(parts))
        assert 0 <= s.direction <= 60 and 0 <= s.motion <= 60 and s.strong == (s.total >= s.needed)
    # Half an hour after a Thursday sunrise: Jupiter rules the day and the hour, and always has its third.
    assert found.planets["jupiter"].time > 45 + 60 + 60


def test_before_sunrise_the_day_is_the_one_before():
    late = calculate(BirthInput(**(SOMEONE | {"birth_date": date(1990, 5, 18)}), local_time=time(5, 0)))
    after = calculate(BirthInput(**(SOMEONE | {"birth_date": date(1990, 5, 18)}), local_time=time(7, 0)))
    assert late.shadbala.planets["jupiter"].time > 105
    assert after.shadbala.planets["venus"].time > 45


def test_when_it_cannot_be_given():
    assert calculate(BirthInput(**SOMEONE, accuracy="unknown")).shadbala is None
    old = load_conventions("2026.1")
    assert calculate(BirthInput(**SOMEONE, local_time=time(6, 30)), old).shadbala is None
    rough = BirthInput(**SOMEONE, local_time=time(6, 30), accuracy="approximate", uncertainty_minutes=30)
    assert not calculate(rough).shadbala.certain
