"""Yogas against a second reading of the verses, and against charts whose answer the verse gives directly."""

import json
import random
from datetime import date, datetime, time
from pathlib import Path

import pytest
from medhodya_engine import BirthInput, calculate
from medhodya_engine.yogas import BY_COUNT, GREAT_PERSON, SEVEN, SHAPES, Signs, nabhasa, yogas

REFERENCE = json.loads((Path(__file__).parents[1] / "golden/reference_charts.json").read_text("utf-8"))[
    "charts"
]
SOMEONE = {"birth_date": date(1990, 5, 17), "latitude": 18.52, "longitude": 73.86, "timezone": "Asia/Kolkata"}


def chart(lagna=1, **houses) -> Signs:
    """Planets by house. Those not named stand with the Sun."""
    rest = houses.get("sun", 1)
    return Signs(lagna, {p: (houses.get(p, rest) + lagna - 2) % 12 + 1 for p in SEVEN})


def found(signs: Signs) -> dict[str, tuple[str, ...]]:
    return {y.name: y.exceptions for y in yogas([signs]).found}


def filled(houses, lagna=1) -> Signs:
    """All seven planets over these houses, each house used."""
    return chart(lagna, **{p: houses[i % len(houses)] for i, p in enumerate(SEVEN)})


# House lists written out from Brihat Jataka 12.4 to 12.9.
@pytest.mark.parametrize(
    ("houses", "name"),
    [
        ((1, 4), "gada"), ((4, 7), "gada"), ((7, 10), "gada"), ((10, 1), "gada"),
        ((1, 7), "shakata"), ((4, 10), "vihaga"),
        ((1, 5, 9), "shringataka"), ((2, 6, 10), "hala"), ((3, 7, 11), "hala"), ((4, 8, 12), "hala"),
        ((1, 4, 7, 10), "kamala"), ((2, 5, 8, 11), "vapi"), ((3, 6, 9, 12), "vapi"),
        ((1, 2, 3, 4), "yupa"), ((4, 5, 6, 7), "ishu"), ((7, 8, 9, 10), "shakti"), ((10, 11, 12, 1), "danda"),
        ((1, 2, 3, 4, 5, 6, 7), "nau"), ((4, 5, 6, 7, 8, 9, 10), "kuta"),
        ((7, 8, 9, 10, 11, 12, 1), "chhatra"), ((10, 11, 12, 1, 2, 3, 4), "chapa"),
        ((2, 3, 4, 5, 6, 7, 8), "ardha_chandra"), ((12, 1, 2, 3, 4, 5, 6), "ardha_chandra"),
        ((2, 4, 6, 8, 10, 12), "samudra"), ((1, 3, 5, 7, 9, 11), "chakra"),
        ((3,), "gola"), ((2, 3), "yuga"), ((1, 2, 3), "shula"), ((2, 3, 4, 5), "kedara"),
        ((2, 3, 4, 5, 6), "pasha"), ((2, 3, 4, 5, 6, 7), "damini"), ((1, 2, 3, 4, 5, 6, 8), "vallaki"),
    ],
)  # fmt: skip
@pytest.mark.parametrize("lagna", [1, 6, 12])
def test_nabhasa_shapes(houses, name, lagna):
    assert nabhasa(filled(houses, lagna)) == name


def test_nabhasa_by_kind_of_sign_and_by_benefics():
    # Two signs of one kind that are no shape: 2 and 5 from the Lagna.
    assert [nabhasa(filled((2, 5), lagna)) for lagna in (3, 1, 2)] == ["rajju", "musala", "nala"]
    assert nabhasa(chart(mercury=1, jupiter=4, venus=10, sun=2, mars=3, saturn=5, moon=8)) == "srak"
    assert nabhasa(chart(sun=1, mars=4, saturn=7, mercury=2, venus=3, jupiter=5, moon=8)) == "sarpa"
    # Both kinds in the kendras: neither, so the signs are counted.
    assert nabhasa(chart(sun=1, mars=4, saturn=7, mercury=10, venus=3, jupiter=5, moon=8)) == "vallaki"


def test_shapes_are_distinct():
    assert len(set(SHAPES.values()) | set(BY_COUNT) | {"rajju", "musala", "nala", "srak", "sarpa"}) == 30


@pytest.mark.parametrize(
    ("planet", "signs", "name"),
    [
        ("mars", {1, 8, 10}, "ruchaka"),
        ("mercury", {3, 6}, "bhadra"),
        ("jupiter", {9, 12, 4}, "hamsa"),
        ("venus", {2, 7, 12}, "malavya"),
        ("saturn", {10, 11, 7}, "shasha"),
    ],
)
def test_five_great_persons(planet, signs, name):
    for sign in range(1, 13):
        for lagna in range(1, 13):
            s = Signs(lagna, {p: sign if p == planet else 1 for p in SEVEN})
            assert (name in found(s)) == (sign in signs and (sign - lagna) % 3 == 0)


def test_one_planet_ruling_a_kendra_and_a_trikona():
    at = {
        lagna: next((y.planets[0] for y in yogas([chart(lagna)]).found if y.name == "yogakaraka"), None)
        for lagna in range(1, 13)
    }
    assert at == {
        1: None, 2: "saturn", 3: None, 4: "mars", 5: "mars", 6: None,
        7: "saturn", 8: None, 9: None, 10: "venus", 11: "venus", 12: None,
    }  # fmt: skip


def test_lords_of_nine_and_ten():
    # Karka: Jupiter rules 9, Mars 10. Exchange, both together, one alone, and neither.
    for jupiter, mars, expected in ((10, 9, True), (9, 9, True), (10, 10, True), (10, 3, True), (3, 9, True),
                                    (9, 3, False), (3, 10, False), (3, 3, False)):  # fmt: skip
        assert ("dharma_karma" in found(chart(4, jupiter=jupiter, mars=mars))) == expected
    # Mithuna: Saturn rules 9 and also 8. Mesha: Saturn rules 10 and also 11. Laghu Parashari sets both aside.
    assert found(chart(3, saturn=10, jupiter=9))["dharma_karma"] == ("rules_8_or_11",)
    assert found(chart(1, saturn=9, jupiter=10))["dharma_karma"] == ("rules_8_or_11",)
    assert found(chart(4, jupiter=10, mars=9))["dharma_karma"] == ()
    # Mesha: 9th lord Jupiter in 2, 2nd lord Venus in 9, Lagna lord Mars in 5.
    assert "khadga" in found(chart(1, jupiter=2, venus=9, mars=5))
    assert "khadga" not in found(chart(1, jupiter=2, venus=9, mars=6))


def test_moon_and_sun_yogas():
    base = {"sun": 6, "moon": 2, "mars": 6, "mercury": 6, "jupiter": 6, "venus": 6, "saturn": 6}
    at = lambda **change: found(chart(**{**base, **change}))  # noqa: E731
    assert at()["kemadruma"] == ()
    assert at(mars=2)["kemadruma"] == ("moon_joined",)
    assert at(moon=1)["kemadruma"] == ("moon_in_kendra",)
    assert at(sun=3)["kemadruma"] == ()  # the Sun does not count
    assert "sunapha" in at(mars=3) and "anapha" in at(mars=1) and "durudhura" in at(mars=3, venus=1)
    assert not {"sunapha", "anapha", "kemadruma"} & set(at(mars=3, venus=1))
    assert "veshi" in at(mars=7) and "voshi" in at(mars=5) and "ubhayachari" in at(mars=7, saturn=5)
    assert not {"veshi", "voshi", "ubhayachari"} & set(at(moon=7))  # nor does the Moon here
    for h in range(1, 13):
        assert ("gajakesari" in at(jupiter=h)) == (h in {2, 5, 8, 11})
        assert ("adhi" in at(mercury=7, venus=8, jupiter=h)) == (h in {7, 8, 9})
        # Mercury, Jupiter and Venus stand together, so only one of them needs to reach a tenth house.
        assert ("amala" in at(mercury=1, venus=1, jupiter=h)) == (h in {10, 11})
        assert ("vasumat_lagna" in at(mercury=3, venus=3, jupiter=h)) == (h in {3, 6, 10, 11})
        assert ("vasumat_moon" in at(mercury=4, venus=4, jupiter=h)) == (h in {4, 7, 11, 12})


def test_mangal_dosha():
    for h in range(1, 13):
        bad = h in {1, 4, 7, 8, 12}
        assert found(chart(mars=h, saturn=2, sun=2)).get("mangal_dosha") == (() if bad else None)
        assert found(chart(mars=1, saturn=h, sun=2))["mangal_dosha"] == (("saturn",) if bad else ())


@pytest.mark.parametrize("case", REFERENCE[::5], ids=lambda c: f"{c['kind']}-{c['utc']}")
def test_whole_charts_use_the_reference_signs(case):
    birth = datetime.fromisoformat(case["utc"])
    got = calculate(BirthInput(birth.date(), case["latitude"], case["longitude"], "Etc/UTC", birth.time()))
    signs = Signs(case["ascendant"]["sign"], {p: case["planets"][p]["sign"] for p in SEVEN})
    assert got.yogas == yogas([signs])


def test_every_chart_has_one_nabhasa_and_one_moon_yoga():
    pick = random.Random(1)
    shapes = set(SHAPES.values()) | set(BY_COUNT) | {"rajju", "musala", "nala", "srak", "sarpa"}
    for _ in range(2000):
        names = set(found(Signs(pick.randint(1, 12), {p: pick.randint(1, 12) for p in SEVEN})))
        assert len(names & shapes) == 1
        assert len(names & {"sunapha", "anapha", "durudhura", "kemadruma"}) == 1


def test_uncertain_birth_times():
    assert calculate(BirthInput(**SOMEONE, accuracy="unknown")).yogas is None
    rough = calculate(
        BirthInput(**SOMEONE, local_time=time(6, 30), accuracy="approximate", uncertainty_minutes=120)
    ).yogas
    exact = calculate(BirthInput(**SOMEONE, local_time=time(6, 30))).yogas
    assert all(y.certain for y in exact.found) and not all(y.certain for y in rough.found)
    assert {y.name for y in exact.found} <= {y.name for y in rough.found}
    # An exception is given only if it holds throughout.
    both = [chart(mars=1, saturn=1, sun=2), chart(mars=1, saturn=2, sun=2)]
    assert next(y for y in yogas(both).found if y.name == "mangal_dosha").exceptions == ()


@pytest.mark.parametrize("language", ["hi", "en"])
def test_every_yoga_has_its_words(language):
    messages = json.loads(
        (Path(__file__).parents[2] / f"apps/web/messages/{language}.json").read_text("utf-8")
    )
    words = messages["yogas"]
    shapes = set(SHAPES.values()) | set(BY_COUNT) | {"rajju", "musala", "nala", "srak", "sarpa"}
    others = {
        "sunapha", "anapha", "durudhura", "kemadruma", "gajakesari", "adhi", "veshi", "voshi", "ubhayachari",
        "amala", "vasumat_lagna", "vasumat_moon", "yogakaraka", "dharma_karma", "khadga", "mangal_dosha",
        *GREAT_PERSON.values(),
    }  # fmt: skip
    assert set(words["list"]) == shapes | others
    assert set(words["exceptions"]) == {"moon_in_kendra", "moon_joined", "rules_8_or_11", "saturn"}
