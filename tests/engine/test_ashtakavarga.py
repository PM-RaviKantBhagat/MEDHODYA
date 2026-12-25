"""Ashtakavarga against the totals the books give and a second count made the other way round."""

import random
from datetime import date, time

from medhodya_engine import BirthInput, calculate
from medhodya_engine.ashtakavarga import PLACES, REFERENCES, ashtakavarga
from medhodya_engine.yogas import SEVEN, Signs

SOMEONE = {"birth_date": date(1990, 5, 17), "latitude": 18.52, "longitude": 73.86, "timezone": "Asia/Kolkata"}


def test_the_tables_add_up_to_the_traditional_totals():
    totals = {planet: sum(len(places) for places in rows) for planet, rows in PLACES.items()}
    assert totals == {
        "sun": 48, "moon": 49, "mars": 39, "mercury": 54, "jupiter": 56, "venus": 52, "saturn": 39,
    }  # fmt: skip
    assert sum(totals.values()) == 337  # Iyer's notes to chapter 9 give this sum
    assert all(tuple(sorted(set(places))) == places for rows in PLACES.values() for places in rows)


def test_every_point_is_placed_from_its_reference():
    pick = random.Random(2)
    for _ in range(200):
        s = Signs(pick.randint(1, 12), {p: pick.randint(1, 12) for p in SEVEN})
        got = ashtakavarga([s])
        assert sum(got.totals) == 337 and got.certain
        for planet in SEVEN:
            count = [0] * 12
            for reference, places in zip(REFERENCES, PLACES[planet], strict=True):
                start = s.lagna if reference == "lagna" else s.planets[reference]
                for place in places:
                    count[(start + place - 2) % 12] += 1
            assert got.points[planet] == tuple(count)


def test_everything_in_one_sign():
    # All eight in Mesha: a sign's points are the number of rows that hold its house number.
    got = ashtakavarga([Signs(1, dict.fromkeys(SEVEN, 1))])
    assert got.points["mars"][0] == 3  # verse 3: the 1st from Mars, Saturn and the Lagna
    assert [got.points[p][10] for p in SEVEN] == [7, 8, 8, 8, 7, 8, 8]  # the 11th favours almost everyone


def test_uncertain_birth_times():
    assert calculate(BirthInput(**SOMEONE, accuracy="unknown")).ashtakavarga is None
    exact = calculate(BirthInput(**SOMEONE, local_time=time(6, 30))).ashtakavarga
    rough = calculate(
        BirthInput(**SOMEONE, local_time=time(6, 30), accuracy="approximate", uncertainty_minutes=120)
    ).ashtakavarga
    assert exact.certain and not rough.certain and exact.points == rough.points
