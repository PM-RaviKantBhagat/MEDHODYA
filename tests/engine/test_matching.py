"""Ashtakoota points against the printed tables and verses listed in docs/RULE_SOURCES.md."""

from datetime import date, time
from itertools import combinations, product

import pytest
from medhodya_engine import BirthInput
from medhodya_engine import matching as m

DELHI = {"latitude": 28.61, "longitude": 77.21, "timezone": "Asia/Kolkata"}
# One Moon in the middle of every Pada.
MOONS = [m.moon((i + 0.5) * 10 / 3) for i in range(108)]


def at(nakshatra: int, pada: int) -> m.Moon:
    return MOONS[(nakshatra - 1) * 4 + pada - 1]


def points(bride: m.Moon, groom: m.Moon) -> dict[str, float]:
    return {k.name: k.points for k in m.compare(bride, groom)}


def test_every_pair_of_moons_stays_within_the_36_points():
    most = [("varna", 1), ("vashya", 2), ("tara", 3), ("yoni", 4),
            ("graha_maitri", 5), ("gana", 6), ("bhakoot", 7), ("nadi", 8)]  # fmt: skip
    totals = set()
    for bride, groom in product(MOONS, MOONS):
        kootas = m.compare(bride, groom)
        assert [(k.name, k.most) for k in kootas] == most
        assert all(0 <= k.points <= k.most for k in kootas)
        totals.add(sum(k.points for k in kootas))
    assert min(totals) >= 0 and max(totals) <= 36


def test_only_varna_and_gana_depend_on_who_is_the_bride():
    for a, b in combinations(MOONS, 2):
        one, other = points(a, b), points(b, a)
        assert {k for k in one if one[k] != other[k]} <= {"varna", "gana"}


def test_a_pair_worked_by_hand():
    """Bride: Ashwini, Mesha. Groom: Bharani, Mesha."""
    assert points(at(1, 1), at(2, 1)) == {
        "varna": 1,  # both Kshatriya
        "vashya": 2,  # both four-footed
        "tara": 3,  # 2nd from her, 27th or 9th from him
        "yoni": 2,  # horse and elephant
        "graha_maitri": 5,  # both Mars
        "gana": 5,  # she is Deva, he is Manushya
        "bhakoot": 7,  # one sign
        "nadi": 8,  # Adya and Madhya
    }


def test_lords_match_the_printed_table():
    """Mahidhar's edition, p. 107, but for two cells where the page contradicts verses 27 and 28."""
    order = ("sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn")
    printed = [
        (5, 5, 5, 3, 5, 0, 0),
        (5, 5, 4, 1, 4, 0.5, 0.5),
        (5, 4, 5, 0.5, 5, 3, 0.5),
        (3, 1, 0.5, 5, 0.5, 5, 4),
        (5, 4, 5, 0.5, 5, 0.5, 3),
        (5, 0.5, 3, 5, 0.5, 5, 5),
        (0, 0.5, 0.5, 4, 3, 5, 5),
    ]
    differs = {
        (a, b): m._lord_points(a, b)
        for i, a in enumerate(order)
        for j, b in enumerate(order)
        if m._lord_points(a, b) != printed[i][j]
    }
    # Mercury is neutral to the Sun and the Sun a friend to Mercury: 4. The Sun and Venus are enemies: 0.
    assert differs == {("sun", "mercury"): 4, ("mercury", "sun"): 4, ("venus", "sun"): 0}


def test_yoni_keeps_0_for_the_seven_enmities_and_4_for_the_same_animal():
    assert set(m.YONI) == set(m.ANIMALS) and len(m.GREAT_ENEMIES) == 7
    for a, b in product(m.ANIMALS, m.ANIMALS):
        low, high = m._yoni(a, b)
        enemies = frozenset((a, b)) in m.GREAT_ENEMIES
        assert (low == 0) == enemies and (low == 4) == (a == b)
        assert high is None or low < high <= 3
        if enemies:
            assert 0 in (m.YONI_POINTS[m.ANIMALS.index(a)][m.ANIMALS.index(b)],
                         m.YONI_POINTS[m.ANIMALS.index(b)][m.ANIMALS.index(a)])  # fmt: skip
    assert m._yoni("cow", "buffalo") == (3, None)  # the page has 5 in one half
    assert m._yoni("cat", "serpent") == (1, 3)


@pytest.mark.parametrize(
    "bride, groom, expected",
    [("deva", "deva", 6), ("manushya", "deva", 6), ("deva", "manushya", 5), ("deva", "rakshasa", 1),
     ("rakshasa", "deva", 0), ("manushya", "rakshasa", 0), ("rakshasa", "manushya", 0)],
)  # fmt: skip
def test_gana(bride, groom, expected):
    first, second = (m.GANA.index(g) + 1 for g in (bride, groom))
    assert points(at(first, 1), at(second, 1))["gana"] == expected


def test_each_group_has_nine_nakshatras_and_nadi_turns_back_on_itself():
    for table in (m.GANA, m.NADI):
        assert all(table.count(group) == 9 for group in set(table)) and len(table) == 27
    adya = [i + 1 for i, n in enumerate(m.NADI) if n == "adya"]
    assert adya == [1, 6, 7, 12, 13, 18, 19, 24, 25]
    antya = [i + 1 for i, n in enumerate(m.NADI) if n == "antya"]
    assert antya == [3, 4, 9, 10, 15, 16, 21, 22, 27]


def test_vashya_divides_dhanu_and_makara_in_the_middle():
    assert [m.moon(x).vashya for x in (254.9, 255, 284.9, 285)] == [
        "human", "quadruped", "quadruped", "water",
    ]  # fmt: skip


def noted(bride: m.Moon, groom: m.Moon) -> tuple[str, ...]:
    return m.exceptions(bride, groom, m.compare(bride, groom))


def test_exceptions_are_listed_and_change_no_points():
    # One Nakshatra, two Padas: Nadi stays 0 and the exception is named.
    assert points(at(1, 1), at(1, 3))["nadi"] == 0 and noted(at(1, 1), at(1, 3)) == ("nadi_close",)
    assert noted(at(1, 1), at(1, 1)) == ()  # the same Pada is not excused
    # Mesha and Vrishchika are 6 and 8 apart and share Mars. Bharani and Anuradha share a Nadi; Vishakha does not.
    assert points(at(2, 1), at(16, 4))["bhakoot"] == 0
    assert "bhakoot_same_lord" in noted(at(2, 1), at(16, 4))
    assert "bhakoot_same_lord" not in noted(at(2, 1), at(17, 1))


def test_a_known_time_gives_every_koota():
    found = m.match(
        BirthInput(date(1995, 3, 4), local_time=time(6, 30), **DELHI),
        BirthInput(date(1992, 8, 14), local_time=time(16, 30), **DELHI),
    )
    assert (found.bride.nakshatra, found.groom.nakshatra) == (27, 24)
    assert found.lowest == found.highest == sum(k.points for k in found.kootas) == 15.5


def test_an_unknown_time_gives_a_range_that_holds_every_hour():
    groom = BirthInput(date(1992, 8, 14), local_time=time(16, 30), **DELHI)
    day = date(1995, 3, 4)
    found = m.match(BirthInput(day, accuracy="unknown", **DELHI), groom)
    assert found.bride is None and found.groom is not None and found.kootas == ()
    hourly = [m.match(BirthInput(day, local_time=time(h), **DELHI), groom) for h in range(24)]
    assert {found.lowest, found.highest} == {
        min(h.lowest for h in hourly),
        max(h.highest for h in hourly),
    }
    assert found.lowest < found.highest


def test_a_clock_time_that_came_twice_counts_both():
    london = {"latitude": 51.5, "longitude": -0.12, "timezone": "Europe/London"}
    birth = BirthInput(date(2020, 10, 25), local_time=time(1, 30), **london)
    moons = m._moons(birth, m.load_conventions())
    for fold in (0, 1):
        one = BirthInput(date(2020, 10, 25), local_time=time(1, 30), fold=fold, **london)
        assert m._moons(one, m.load_conventions())[0] in moons
