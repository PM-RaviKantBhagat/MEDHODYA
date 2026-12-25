"""Brihat Jataka 8, 14 to 18, 20 and 23, and Jataka Chandrika 5 to 12, against cases the verses give directly."""

from datetime import date, datetime, time

import pytest
from medhodya_engine import BirthInput, astronomy, calculate
from medhodya_engine.readings import SHARES, dasha_kind, hidden, lordship, readings, standing
from medhodya_engine.yogas import SEVEN

SOMEONE = {"birth_date": date(1990, 5, 17), "latitude": 18.52, "longitude": 73.86, "timezone": "Asia/Kolkata"}


def at(sign: int, degree: float = 15) -> float:
    return (sign - 1) * 30 + degree


def sky(everything_in: int, **signs: int) -> dict[str, float]:
    return {p: at(signs.get(p, everything_in)) for p in (*SEVEN, "rahu", "ketu")}


def rules(lagna, longitudes, lost=frozenset()) -> dict:
    return {r.rule: r for r in readings([(lagna, longitudes)], lost).found}


def test_how_each_planet_stands_in_each_sign():
    """1.13 and 1.14, and the natural friendships of the marriage tables. e: exalted, m: Moolatrikona, o: own,
    f: friend, n: neutral, x: enemy, d: debilitated."""
    letters = {"exalted": "e", "moolatrikona": "m", "own": "o", "friend": "f", "neutral": "n", "enemy": "x",
               "fallen": "d"}  # fmt: skip
    got = {p: "".join(letters[standing(p, s)] for s in range(1, 13)) for p in SEVEN}
    assert got["sun"] == "exnfmndffxxf"
    assert got["moon"] == "nefoffndnnnn"
    assert got["mars"] == "mnxdfxnofenf"
    assert got["mercury"] == "nfoxfefnnnnd"
    assert got["jupiter"] == "fxxefxxfmdno"
    assert got["venus"] == "nofxxdmnnffe"
    assert got["saturn"] == "dffxxfexnomn"


def test_repeats_and_special_cases_of_chapter_20():
    everywhere = rules(1, sky(6))  # Lagna Mesha, all seven in the 6th
    assert {f"{p}.house.6" for p in SEVEN} <= set(everywhere)
    assert "saturn.house.1.7" in rules(7, sky(3, saturn=7))
    assert "saturn.house.1" in rules(1, sky(3, saturn=1))
    assert "moon.house.1.4" in rules(4, sky(3, moon=4))
    assert "moon.house.1" in rules(5, sky(3, moon=5))
    assert {"venus.house.pisces", "venus.house.9"} <= set(rules(4, sky(3, venus=12)))


def test_the_sun_in_its_exaltation_degree_has_its_own_words():
    for degree, rule in ((8.9, "sun.sign.1"), (9.5, "sun.sign.1.deep"), (10.1, "sun.sign.1")):
        found = rules(None, {**sky(3), "sun": at(1, degree)})
        assert [r for r in found if r.startswith("sun.sign")] == [rule]


def test_how_much_of_a_house_comes():
    """20.11: the good falls as the hard rises, and a planet lost in the Sun's light counts as fallen."""
    found = rules(1, sky(3, jupiter=4, saturn=1))
    assert (found["jupiter.house.4"].good, found["jupiter.house.4"].hard) == ("full", "none")
    assert (found["saturn.house.1"].good, found["saturn.house.1"].hard) == ("none", "full")
    lost = rules(1, sky(3, jupiter=4), frozenset({"jupiter"}))["jupiter.house.4"]
    assert (lost.good, lost.hard) == ("none", "full")
    assert found["jupiter.sign.4"].good is None  # the verse speaks of houses
    amount = ["none", "under_quarter", "quarter", "half", "three_quarters", "full"]
    order = ["exalted", "moolatrikona", "own", "friend", "enemy", "fallen"]
    goods = [amount.index(SHARES[s][0]) for s in order]
    hards = [amount.index(SHARES[s][1]) for s in order]
    assert goods == sorted(goods, reverse=True) and hards == sorted(hards)


def test_two_planets_together():
    """14.5: three planets in one sign are read as three pairs."""
    found = rules(1, {**sky(2, sun=5, moon=5, mars=5), "mercury": at(7), "jupiter": at(8), "venus": at(9),
                      "saturn": at(10)})  # fmt: skip
    assert {r for r in found if ".with." in r} == {"sun.with.moon", "sun.with.mars", "moon.with.mars"}


@pytest.mark.parametrize(
    "planet, longitude, kind",
    [
        ("sun", at(1, 10), "good"),  # Mesha 10: Navamsa Karka, a friend's. The exaltation degree, Sampurna
        ("sun", at(7, 9), "mixed"),  # fallen in Tula, but in Dhanu Navamsa, a friend's: note c to 8.7
        ("sun", at(7, 12), "hard"),  # Navamsa Makara, an enemy's: Anishta
        ("sun", at(7, 1), "mixed"),  # Vargottama in the sign of its fall, note c to 8.7
        ("jupiter", at(9, 11), "mixed"),  # past its exaltation, Navamsa Karka: Madhyama, 8.6
        ("sun", at(5, 21), "mixed"),  # own sign, Navamsa Tula: Misraphala, 8.7
        ("moon", at(6, 1), "open"),
        ("saturn", at(12, 2), "open"),
    ],
)
def test_kind_of_dasha(planet, longitude, kind):
    assert dasha_kind(planet, longitude) == kind


def test_lords_of_houses():
    """Jataka Chandrika, notes to stanza 5: for Lagna Vrishabha, Mercury and Saturn are good, and Jupiter, Venus
    and the Moon, lords of the 11th, the 6th and the 3rd, are not."""
    tones = {p: lordship(p, 2) for p in SEVEN}
    assert tones["mercury"].houses == (2, 5) and tones["saturn"].houses == (9, 10)
    assert tones["mercury"].tone == tones["saturn"].tone == "good"
    assert tones["jupiter"].tone == tones["moon"].tone == "hard"
    assert tones["venus"].tone == "mixed"  # it rules the Lagna as well
    # Stanza 8: the lord of the 8th that also rules the Lagna is good. Mars for Mesha, Venus for Tula.
    assert "eighth" not in lordship("mars", 1).reasons and "eighth" not in lordship("venus", 7).reasons
    assert "eighth" in lordship("mercury", 11).reasons
    # Stanza 10: the Sun rules the 8th for Makara and the Moon for Dhanu.
    assert lordship("sun", 10).reasons == lordship("moon", 9).reasons == ("eighth_harmless",)
    assert sorted(h for p in SEVEN for h in lordship(p, 5).houses) == list(range(1, 13))


def test_rahu_and_ketu_take_the_house_and_the_company():
    nodes = readings([(12, {**sky(5), "rahu": at(3), "ketu": at(9), "venus": at(3, 2)})]).nodes
    assert (nodes["rahu"].house, nodes["rahu"].companions) == (4, ("venus",))  # the translator's own example
    assert (nodes["ketu"].house, nodes["ketu"].companions) == (10, ())


def test_the_seventh_house():
    """23.1: held or seen by a benefic planet or by its own lord."""
    assert rules(1, sky(2, venus=7))["seventh.held"].planets == ("venus",)
    assert rules(1, sky(8, saturn=8, mercury=1))["seventh.held"].planets == ("mercury",)
    assert "jupiter" in rules(1, sky(8, jupiter=3))["seventh.held"].planets  # its 5th sight
    assert "seventh.held" not in rules(1, sky(8))


def test_planets_lost_in_the_light_of_the_sun():
    def lost(moment):
        tt = astronomy.times([moment]).tt
        return hidden(tt, dict.fromkeys(SEVEN, 1.0), 28.61)

    assert "moon" in lost(datetime(2025, 3, 29, 10))  # new moon
    assert "moon" not in lost(datetime(2025, 4, 13))  # full moon
    assert "jupiter" in lost(datetime(2025, 6, 24)) and "jupiter" not in lost(datetime(2026, 1, 10))
    assert "saturn" in lost(datetime(2025, 3, 12)) and "saturn" not in lost(datetime(2025, 9, 21))


def test_uncertain_birth_times():
    exact = calculate(BirthInput(**SOMEONE, local_time=time(6, 30))).readings
    rough = calculate(
        BirthInput(**SOMEONE, local_time=time(6, 30), accuracy="approximate", uncertainty_minutes=120)
    ).readings
    unknown = calculate(BirthInput(**SOMEONE, accuracy="unknown")).readings
    assert all(r.certain for r in exact.found) and set(exact.lords) == set(SEVEN) and len(exact.nodes) == 2
    assert {r.rule for r in exact.found} <= {r.rule for r in rough.found}
    assert not all(r.certain for r in rough.found) and rough.lords == rough.nodes == {}
    assert unknown.lords == unknown.nodes == {}
    assert not [r for r in unknown.found if r.rule.split(".")[0] == "rising" or ".house." in r.rule]
    # The Moon changes sign on that day, so either is possible.
    assert [r.certain for r in unknown.found if r.rule.startswith("moon.sign")] == [False, False]
