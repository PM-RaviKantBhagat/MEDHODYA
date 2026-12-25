"""Edges of signs, Nakshatras, Padas, D9 and D10, in exact fractions."""

from fractions import Fraction

import pytest
from medhodya_engine import zodiac as z

SECOND = 1 / 3600


@pytest.mark.parametrize(
    ("parts", "read"),
    [
        (12, z.sign),
        (27, z.nakshatra),
        (108, lambda x: (z.nakshatra(x) - 1) * 4 + z.pada(x)),
    ],
)
def test_edges_belong_to_the_part_that_begins(parts, read):
    for i in range(parts):
        edge = float(Fraction(360 * i, parts))
        assert read(edge) == i + 1
        assert read(edge + SECOND) == i + 1
        assert read((edge - SECOND) % 360) == (i - 1) % parts + 1


def test_navamsa_matches_the_textbook_rule_everywhere():
    """Movable signs count from themselves, fixed signs from the ninth, dual signs from the fifth."""
    for i in range(108):
        s, part = divmod(i, 9)
        expected = (s + (0, 8, 4)[s % 3] + part) % 12 + 1
        edge = float(Fraction(10 * i, 3))
        assert [z.navamsa_sign(edge), z.navamsa_sign(edge + 10 / 3 - SECOND)] == [expected] * 2


def test_dashamsa_edges():
    for i in range(120):
        s, part = divmod(i, 10)
        expected = (s + (8 if s % 2 else 0) + part) % 12 + 1
        assert [z.dashamsa_sign(3.0 * i), z.dashamsa_sign(3.0 * i + 3 - SECOND)] == [expected] * 2


def test_worked_examples():
    # 45 degrees: 15 degrees of Vrishabha; Rohini runs from 40 to 53 deg 20', so 5 degrees in is its second Pada.
    assert (z.sign(45), z.degree_in_sign(45), z.nakshatra(45), z.pada(45)) == (2, 15, 4, 2)
    assert (z.sign(359.9999), z.nakshatra(359.9999), z.pada(359.9999), z.navamsa_sign(359.9999)) == (
        12,
        27,
        4,
        12,
    )
    assert (z.house(2, 2), z.house(1, 2), z.house(8, 2)) == (1, 12, 7)


def test_distance_to_edge():
    assert z.distance_to_edge(30 + 10 * SECOND) == pytest.approx(10, abs=1e-6)
    assert z.distance_to_edge(30 - 10 * SECOND) == pytest.approx(10, abs=1e-6)
