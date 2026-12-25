"""Dividing the zodiac. Longitudes are sidereal degrees, 0 up to but not including 360.

A position exactly on an edge belongs to the part that begins there. Signs are 1 (Mesha) to 12 (Meena).
"""

from math import floor

PADA = 10 / 3  # degrees
# Floating point can put an exact edge a hair below itself. This is about 0.000004 arcseconds.
_NUDGE = 1e-9


def _part(longitude: float, parts_in_circle: int) -> int:
    """Which of n equal parts, counted from 0. Multiplying first keeps exact edges exact."""
    return floor((longitude % 360) * parts_in_circle / 360 + _NUDGE) % parts_in_circle


def sign(longitude: float) -> int:
    return _part(longitude, 12) + 1


def degree_in_sign(longitude: float) -> float:
    return max(0.0, longitude % 360 - 30 * (sign(longitude) - 1))


def nakshatra(longitude: float) -> int:
    """1 (Ashwini) to 27 (Revati)."""
    return _part(longitude, 27) + 1


def pada(longitude: float) -> int:
    return _part(longitude, 108) % 4 + 1


def navamsa_sign(longitude: float) -> int:
    """D9: each sign in nine parts of 3 deg 20', counted without a break from Mesha."""
    return _part(longitude, 108) % 12 + 1


def dashamsa_sign(longitude: float) -> int:
    """D10: each sign in ten parts of 3 deg. Odd signs count from themselves, even signs from the ninth."""
    part = _part(longitude, 120)
    s, tenth = part // 10, part % 10
    return (s + tenth + (0 if s % 2 == 0 else 8)) % 12 + 1


def divisional_sign(longitude: float, division: int) -> int:
    return {1: sign, 9: navamsa_sign, 10: dashamsa_sign}[division](longitude)


def house(planet_sign: int, ascendant_sign: int) -> int:
    """Whole-sign house: the rising sign is the first house."""
    return (planet_sign - ascendant_sign) % 12 + 1


def distance_to_edge(longitude: float) -> float:
    """Arcseconds to the nearest Pada edge. Every sign and Nakshatra edge is also a Pada edge."""
    within = longitude % PADA
    return min(within, PADA - within) * 3600
