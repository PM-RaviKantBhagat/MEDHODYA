"""Divisional charts against the book's worked example and printed tables, and rough birth times."""

from datetime import date, time

import pytest
from medhodya_engine import BirthInput
from medhodya_engine import vargas as v
from medhodya_engine.astronomy import PLANETS

SOMEONE = {"birth_date": date(1990, 5, 17), "latitude": 18.52, "longitude": 73.86, "timezone": "Asia/Kolkata"}


def born(at: time | None, minutes: int | None = None) -> v.Vargas:
    accuracy = "unknown" if at is None else "approximate" if minutes else "exact"
    return v.vargas(BirthInput(**SOMEONE, local_time=at, accuracy=accuracy, uncertainty_minutes=minutes))


@pytest.mark.parametrize(
    ("division", "sign"),
    [(2, 4), (3, 4), (4, 7), (7, 12), (16, 5), (20, 6), (24, 10), (27, 5)],
)
def test_the_books_worked_example(division, sign):
    """Pages 22 to 31 use one Lagna, 3 signs 8 deg 45'. That is the very end of a D24 part, which the book
    gives to the part before and we give to the part after, so this stops a minute of arc short of it."""
    assert v.varga_sign(98 + 44 / 60, division) == sign


@pytest.mark.parametrize(
    ("division", "part", "row"),
    [  # rows of the printed tables, Mesha to Meena
        (2, 1, [5, 4] * 6),
        (2, 2, [4, 5] * 6),
        (3, 2, [5, 6, 7, 8, 9, 10, 11, 12, 1, 2, 3, 4]),
        (4, 4, [10, 11, 12, 1, 2, 3, 4, 5, 6, 7, 8, 9]),
        (7, 1, [1, 8, 3, 10, 5, 12, 7, 2, 9, 4, 11, 6]),
        (12, 12, [12, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]),
        (16, 3, [3, 7, 11] * 4),
        (20, 2, [2, 10, 6] * 4),
        (24, 24, [4, 3] * 6),
        (27, 12, [12, 3, 6, 9] * 3),
        (60, 1, [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]),
    ],
)
def test_printed_tables(division, part, row):
    middle = (part - 0.5) * 30 / division
    assert [v.varga_sign(30 * s + middle, division) for s in range(12)] == row


@pytest.mark.parametrize("division", v.DIVISIONS)
def test_edges_belong_to_the_next_part(division):
    for k in range(12 * division):
        edge, width = k * 30 / division, 30 / division
        assert v.varga_sign(edge, division) == v.varga_sign(edge + width / 2, division)


def test_shashtyamsa_by_the_verse():
    """Verse 90: double the degrees, take twelves away, add one, and count from the sign."""
    for tenths in range(1, 3600, 7):
        longitude = tenths / 10 + 0.01
        count = int(longitude % 30 * 2) % 12 + 1
        assert v.varga_sign(longitude, 60) == (int(longitude // 30) + count - 1) % 12 + 1


def test_trimsamsa_names_rulers():
    assert [v.trimsamsa_ruler(x) for x in (4, 9, 17, 24, 29)] == [
        "mars",
        "saturn",
        "jupiter",
        "mercury",
        "venus",
    ]
    assert [v.trimsamsa_ruler(30 + x) for x in (4, 11, 19, 24, 29)] == [
        "venus", "mercury", "jupiter", "saturn", "mars",
    ]  # fmt: skip


@pytest.mark.parametrize("division", [1, 5, 30, *v.UNSOURCED])
def test_no_sign_without_a_source(division):
    with pytest.raises(ValueError, match="no sourced rule"):
        v.varga_sign(10, division)


def test_exact_time_gives_every_sourced_chart():
    found = born(time(6, 30))
    assert tuple(found.charts) == v.DIVISIONS and found.trimsamsa and found.withheld == ()
    assert all(set(c.planets) == set(PLANETS) for c in found.charts.values())
    assert found == born(time(6, 30))


def test_unknown_time_gives_none():
    found = born(None)
    assert found.charts == {} and found.trimsamsa is None
    assert found.withheld == (2, 3, 4, 7, 12, 16, 20, 24, 27, 30, 60)


def test_rough_time_withholds_what_it_cannot_settle():
    exact, rough, rougher = born(time(6, 30)), born(time(6, 30), 5), born(time(6, 30), 180)
    assert 60 in rough.withheld and rough.charts
    assert set(rough.withheld) < set(rougher.withheld)
    assert not set(rough.withheld) & set(rough.charts)
    for division, chart in rough.charts.items():
        assert (chart.ascendant, chart.planets) == (
            exact.charts[division].ascendant,
            exact.charts[division].planets,
        )
        for minute in range(25, 36):
            other = born(time(6, minute)).charts[division]
            assert (other.ascendant, other.planets) == (chart.ascendant, chart.planets)


def test_half_a_minute_that_matters_is_flagged():
    # A D60 part rises in about two minutes, so close to half of all births are within 30 seconds of an edge.
    flags = [born(time(6, m)).charts[60].sensitive for m in range(30)]
    assert 8 <= sum(flags) <= 25
    assert sum(born(time(6, m)).charts[2].sensitive for m in range(30)) <= 3
