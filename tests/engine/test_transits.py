from datetime import UTC, date, datetime, time, timedelta, timezone

import pytest
from medhodya_engine import BirthInput, calculate
from medhodya_engine.transits import transits

IST = timezone(timedelta(hours=5, minutes=30))
SOMEONE = {"birth_date": date(1990, 5, 17), "latitude": 18.52, "longitude": 73.86, "timezone": "Asia/Kolkata"}
BIRTH = datetime(1990, 5, 17, 6, 30, tzinfo=IST)
CHART = calculate(BirthInput(**SOMEONE, local_time=time(6, 30)))


def test_at_the_moment_of_birth_they_are_the_birth_chart():
    found = transits(CHART, BIRTH)
    moon = CHART.planets["moon"].sign
    for name, planet in CHART.planets.items():
        now = found.planets[name]
        assert (now.longitude, now.sign, now.nakshatra, now.pada, now.retrograde) == (
            planet.longitude, planet.sign, planet.nakshatra, planet.pada, planet.retrograde,
        )  # fmt: skip
        assert now.from_lagna == planet.house
        assert now.from_moon == (planet.sign - moon) % 12 + 1
    assert found.planets["moon"].from_moon == 1
    assert found.convention_version == CHART.convention_version


def test_another_day_is_that_days_sky():
    when = datetime(2026, 12, 25, 12, 0, tzinfo=IST)
    other = calculate(BirthInput(when.date(), 28.6, 77.2, "Asia/Kolkata", when.time()))
    found = transits(CHART, when)
    assert {p: t.longitude for p, t in found.planets.items()} == {
        p: x.longitude for p, x in other.planets.items()
    }
    assert found == transits(CHART, when.astimezone(UTC))
    assert found.lagna_sign == CHART.ascendant.sign and found.moon_sign == CHART.planets["moon"].sign


def test_unknown_or_rough_time_is_not_counted_from():
    when = datetime(2026, 12, 25, tzinfo=UTC)
    # The Moon changed sign on this day, so neither count is possible.
    day = transits(calculate(BirthInput(**SOMEONE, accuracy="unknown")), when)
    assert day.moon_sign is None and day.lagna_sign is None
    assert all(p.from_moon is None and p.from_lagna is None and p.sign for p in day.planets.values())
    rough = calculate(
        BirthInput(**SOMEONE, local_time=time(6, 30), accuracy="approximate", uncertainty_minutes=90)
    )
    found = transits(rough, when)
    assert found.lagna_sign is None and found.planets["saturn"].from_lagna is None
    # The next day it stayed in one sign.
    settled = calculate(BirthInput(**SOMEONE | {"birth_date": date(1990, 5, 18)}, accuracy="unknown"))
    assert settled.planets["moon"].sign is not None
    found = transits(settled, when)
    assert found.planets["saturn"].from_moon and found.planets["saturn"].from_lagna is None


def test_refuses_a_moment_it_cannot_place():
    with pytest.raises(ValueError, match="timezone"):
        transits(CHART, datetime(2026, 12, 25))
    with pytest.raises(ValueError, match="year"):
        transits(CHART, datetime(2150, 1, 1, tzinfo=UTC))
