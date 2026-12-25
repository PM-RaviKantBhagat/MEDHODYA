"""Brihat Jataka chapter 10, against charts whose answer the verses give directly."""

from datetime import date, time

from medhodya_engine import BirthInput, calculate
from medhodya_engine.career import career, sources
from medhodya_engine.yogas import SEVEN, Signs

SOMEONE = {"birth_date": date(1990, 5, 17), "latitude": 18.52, "longitude": 73.86, "timezone": "Asia/Kolkata"}
LORD_OF = dict(
    enumerate(
        ["mars", "venus", "mercury", "moon", "sun", "mercury", "venus", "mars", "jupiter", "saturn", "saturn",
         "jupiter"], 1,
    )
)  # fmt: skip


def at(lagna, everything_in, **signs) -> Signs:
    return Signs(lagna, {p: signs.get(p, everything_in) for p in SEVEN})


def test_a_planet_in_the_tenth_from_lagna_or_moon_comes_first():
    # Lagna Mesha: the 10th is Makara. Moon in Karka: the 10th from it is Mesha.
    s = at(1, 2, moon=4, saturn=10, sun=1)
    got = [(x.kind, x.counted_from, x.planet, x.standing, x.sun_exalted) for x in sources(s, {})]
    assert got == [("tenth", "lagna", "saturn", "own", False), ("tenth", "moon", "sun", "friend", True)]
    # Both places at once give the planet twice, once from each.
    assert [x.counted_from for x in sources(at(1, 2, moon=1, mars=10), {})] == ["lagna", "moon"]


def test_the_translators_own_example():
    """Iyer, note c: Lagna Karka, 10th Mesha, its lord Mars in the Navamsa of Dhanu, so Jupiter."""
    s = at(4, 5)
    # From the Moon and the Sun in Simha the 10th is Vrishabha, whose lord is Venus.
    got = [(x.kind, x.counted_from, x.planet) for x in sources(s, {"mars": 9, "venus": 6})]
    assert got == [
        ("navamsa", "lagna", "jupiter"),
        ("navamsa", "moon", "mercury"),
        ("navamsa", "sun", "mercury"),
    ]


def test_every_arrangement_without_a_planet_in_the_tenth_uses_three_lords():
    for lagna in range(1, 13):
        for sign in range(1, 13):
            s = at(lagna, sign)
            d9 = {p: (i * 5 + sign) % 12 + 1 for i, p in enumerate(SEVEN)}
            got = list(sources(s, d9))
            if (sign - lagna) % 12 == 9:
                assert {x.kind for x in got} == {"tenth"} and len(got) == 7
                continue
            assert [x.planet for x in got] == [
                LORD_OF[d9[LORD_OF[(base + 9 - 1) % 12 + 1]]] for base in (lagna, sign, sign)
            ]


def test_sign_of_the_planet():
    # Natural friendships, as in the marriage tables. Lagna Karka puts the 10th in Mesha, ruled by Mars.
    standing = {
        p: next(x.standing for x in sources(at(4, 6, **{p: 1}), {}) if x.planet == p)
        for p in SEVEN
        if p != "moon"
    }
    assert standing == {
        "sun": "friend", "mars": "own", "mercury": "neutral", "jupiter": "friend", "venus": "neutral",
        "saturn": "enemy",
    }  # fmt: skip


def test_wealth_in_many_ways_needs_all_three_benefics():
    d9 = dict.fromkeys(SEVEN, 1)
    assert career([(at(1, 5, mercury=11, jupiter=1, venus=2), d9)]).many_ways
    assert not career([(at(1, 5, mercury=11, jupiter=1, venus=3), d9)]).many_ways


def test_uncertain_birth_times():
    assert calculate(BirthInput(**SOMEONE, accuracy="unknown")).career is None
    exact = calculate(BirthInput(**SOMEONE, local_time=time(6, 30))).career
    rough = calculate(
        BirthInput(**SOMEONE, local_time=time(6, 30), accuracy="approximate", uncertainty_minutes=120)
    ).career
    assert exact.sources and all(x.certain for x in exact.sources)
    assert not all(x.certain for x in rough.sources)
    place = lambda x: (x.kind, x.counted_from, x.planet)  # noqa: E731
    assert {place(x) for x in exact.sources} <= {place(x) for x in rough.sources}
