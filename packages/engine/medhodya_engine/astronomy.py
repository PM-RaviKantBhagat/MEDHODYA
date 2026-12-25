"""Where the planets are, from JPL DE440 through Skyfield. Reads local files only.

Longitudes are apparent, geocentric and measured on the ecliptic of date. Sidereal longitude is
(true tropical longitude - nutation) - mean ayanamsa, so nutation cancels out of the zodiac.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from importlib.metadata import version
from importlib.resources import files
from typing import Any

import numpy as np
from numpy.typing import NDArray
from skyfield.almanac import find_risings, find_settings
from skyfield.api import load, load_file, wgs84
from skyfield.framelib import ecliptic_frame

from medhodya_engine.conventions import Conventions

Array = NDArray[np.float64]
EPHEMERIS_VERSION = f"DE440 (naif-de440 {version('naif-de440')}, skyfield {version('skyfield')})"
PLANETS = ("sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu", "ketu")
# DE440 gives Mars, Jupiter and Saturn as the centre of planet plus moons; the difference is far below 0.1".
_TARGETS = {
    "sun": "sun", "moon": "moon", "mars": "mars barycenter", "mercury": "mercury",
    "jupiter": "jupiter barycenter", "venus": "venus", "saturn": "saturn barycenter",
}  # fmt: skip
_J2000 = 2451545.0
_SPEED_STEP = 0.005  # days either side
_UTC_BEGAN = datetime(1972, 1, 1)


@lru_cache
def _ephemeris() -> Any:
    return load_file(str(files("naif_de440") / "de440.bsp"))


@lru_cache
def _timescale() -> Any:
    return load.timescale(builtin=True)  # tables shipped inside Skyfield; nothing is downloaded


def _julian_day(moment: datetime) -> float:
    midnight = moment.replace(hour=0, minute=0, second=0, microsecond=0)
    return moment.toordinal() + 1721424.5 + (moment - midnight).total_seconds() / 86400


def times(moments: list[datetime]) -> Any:
    """Skyfield times for naive UTC datetimes.

    Clocks followed the Earth's rotation (UT1) before leap seconds began in 1972. Skyfield's own UTC runs
    leap seconds backwards from there, which would put births around 1900 off by 45 seconds.
    """
    ts = _timescale()
    days = np.array([_julian_day(m) for m in moments])
    old = ts.ut1_jd(days).tt
    whole = [m.replace(hour=0, minute=0, second=0, microsecond=0) for m in moments]
    seconds = [(m - w).total_seconds() for m, w in zip(moments, whole, strict=True)]
    new = ts.utc([w.year for w in whole], [w.month for w in whole], [w.day for w in whole], 0, 0, seconds).tt
    return ts.tt_jd(np.where([m < _UTC_BEGAN for m in moments], old, new))


def to_utc(t: Any) -> list[datetime]:
    """The way back from `times`: naive UTC datetimes, to the second."""
    began = _timescale().utc(_UTC_BEGAN.year, 1, 1).tt
    found = []
    for tt, ut1, modern in zip(t.tt, t.ut1, t.utc_datetime(), strict=True):
        if tt >= began:
            moment = modern.astimezone(UTC).replace(tzinfo=None)
        else:
            moment = datetime(2000, 1, 1) + timedelta(days=float(ut1) - 2451544.5)
        found.append((moment + timedelta(milliseconds=500)).replace(microsecond=0))
    return found


def at_tt(days: Array | float) -> Any:
    return _timescale().tt_jd(days)


def _precession(tt: Array) -> Array:
    """General precession in longitude since J2000, IAU 2006, in degrees."""
    t = (tt - _J2000) / 36525
    return np.asarray((5028.796195 * t + 1.1054348 * t**2 + 0.00007964 * t**3) / 3600)


def ayanamsa(tt: Array, conventions: Conventions) -> Array:
    anchor = np.array(conventions.ayanamsa_anchor_tt)
    return np.asarray(conventions.ayanamsa_anchor_degrees + _precession(tt) - _precession(anchor))


def _nutation_and_obliquity(t: Any) -> tuple[Array, Array]:
    """Nutation in longitude, and true obliquity, in degrees."""
    d_psi, d_eps = t._nutation_angles_radians
    c = (t.tdb - _J2000) / 36525
    mean = 84381.406 - 46.836769 * c - 0.0001831 * c**2 + 0.00200340 * c**3  # IAU 2006, arcseconds
    return np.degrees(d_psi), mean / 3600 + np.degrees(d_eps)


def _node(t: Any, node_type: str) -> Array:
    """Rahu on the mean equinox of date, in degrees."""
    if node_type == "mean":
        c = (t.tt - _J2000) / 36525
        return np.asarray(125.0445479 - 1934.1362891 * c + 0.0020754 * c**2 + c**3 / 467441 - c**4 / 60616000)
    # True node: where the plane of the Moon's motion at this instant crosses the ecliptic of date.
    # The plane is taken from positions a minute apart, both seen in the frame of the middle instant.
    ts = _timescale()
    rotation = ecliptic_frame.rotation_at(t)
    moon, earth = _ephemeris()["moon"], _ephemeris()["earth"]
    step = 1 / 1440
    before, after = (
        np.einsum("ij...,j...->i...", rotation, (moon - earth).at(ts.tt_jd(t.tt + d)).position.km)
        for d in (-step, step)
    )
    x, y, _ = np.cross(before, after, axis=0)
    return np.asarray(np.degrees(np.arctan2(x, -y)) - _nutation_and_obliquity(t)[0])


@dataclass(frozen=True)
class Sky:
    """Sidereal longitudes in degrees, one value per moment."""

    longitudes: dict[str, Array]
    speeds: dict[str, Array]  # degrees a day along the sidereal zodiac
    ascendant: Array
    ayanamsa: Array


def longitudes(t: Any, conventions: Conventions, planets: Iterable[str] = PLANETS) -> dict[str, Array]:
    correction = _nutation_and_obliquity(t)[0] + ayanamsa(t.tt, conventions)
    observer = _ephemeris()["earth"].at(t)
    found = {
        name: observer.observe(_ephemeris()[target]).apparent().frame_latlon(ecliptic_frame)[1].degrees
        - correction
        for name, target in _TARGETS.items()
        if name in planets
    }
    if "rahu" in planets or "ketu" in planets:
        found["rahu"] = _node(t, conventions.node_type) - ayanamsa(t.tt, conventions)
        found["ketu"] = found["rahu"] + 180
    return {name: np.asarray(found[name]) % 360 for name in planets}


def _ascendant(t: Any, latitude: float, longitude: float, conventions: Conventions) -> Array:
    """The point of the ecliptic rising on the eastern horizon."""
    nutation, obliquity = _nutation_and_obliquity(t)
    sidereal_time, tilt = np.radians(t.gast * 15 + longitude), np.radians(obliquity)
    rising = np.arctan2(
        np.cos(sidereal_time),
        -(np.sin(sidereal_time) * np.cos(tilt) + np.tan(np.radians(latitude)) * np.sin(tilt)),
    )
    return np.asarray((np.degrees(rising) - nutation - ayanamsa(t.tt, conventions)) % 360)


def midheaven(t: Any, longitude: float, conventions: Conventions) -> Array:
    """The point of the ecliptic on the upper meridian."""
    nutation, obliquity = _nutation_and_obliquity(t)
    sidereal_time = np.radians(t.gast * 15 + longitude)
    top = np.arctan2(np.sin(sidereal_time), np.cos(sidereal_time) * np.cos(np.radians(obliquity)))
    return np.asarray((np.degrees(top) - nutation - ayanamsa(t.tt, conventions)) % 360)


def sun_from_noon(t: Any, longitude: float) -> Array:
    """How far the Sun is from the meridian, 0 at true noon to 180 at true midnight."""
    right_ascension = equatorial("sun", t.tt)[0]
    return np.asarray(np.abs((t.gast * 15 + longitude - right_ascension + 180) % 360 - 180))


# Mean heliocentric longitudes on the mean equinox of date: Meeus, Astronomical Algorithms, table 31.A.
# Degrees, then degrees per Julian century, its square and its cube, from J2000.
_MEAN = {
    "mercury": (252.250906, 149474.0722491, 0.00030350, 0.000000018),
    "venus": (181.979801, 58519.2130302, 0.00031014, 0.000000015),
    "earth": (100.466457, 36000.7698278, 0.00030322, 0.000000020),
    "mars": (355.433000, 19141.6964471, 0.00031052, 0.000000016),
    "jupiter": (34.351519, 3036.3027748, 0.00022330, 0.000000037),
    "saturn": (50.077444, 1223.5110686, 0.00051908, -0.000000030),
}


def mean_longitudes(tt: Array, conventions: Conventions) -> dict[str, Array]:
    """Sidereal mean longitudes: the Sun as seen from the Earth, the five planets as seen from the Sun."""
    c = (tt - _J2000) / 36525
    found = {p: a + b * c + d * c**2 + e * c**3 for p, (a, b, d, e) in _MEAN.items()}
    found["sun"] = found.pop("earth") + 180
    return {p: np.asarray((x - ayanamsa(tt, conventions)) % 360) for p, x in found.items()}


def observe(moments: list[datetime], latitude: float, longitude: float, conventions: Conventions) -> Sky:
    t = times(moments)
    ts = _timescale()
    before = longitudes(ts.tt_jd(t.tt - _SPEED_STEP), conventions)
    after = longitudes(ts.tt_jd(t.tt + _SPEED_STEP), conventions)
    speeds = {p: ((after[p] - before[p] + 180) % 360 - 180) / (2 * _SPEED_STEP) for p in PLANETS}
    return Sky(
        longitudes=longitudes(t, conventions),
        speeds=speeds,
        ascendant=_ascendant(t, latitude, longitude, conventions),
        ayanamsa=ayanamsa(t.tt, conventions),
    )


def sun_and_moon(tt: Array, conventions: Conventions) -> tuple[Array, Array]:
    """Sidereal longitudes in degrees at the given days of Terrestrial Time."""
    found = longitudes(at_tt(tt), conventions, ("sun", "moon"))
    return found["sun"], found["moon"]


def equatorial(planet: str, tt: Array) -> tuple[Array, Array, Array]:
    """Right ascension and declination of date in degrees, and distance in astronomical units."""
    place = _ephemeris()["earth"].at(at_tt(tt)).observe(_ephemeris()[_TARGETS[planet]]).apparent()
    ra, dec, distance = place.radec("date")
    return np.asarray(ra.hours * 15), np.asarray(dec.degrees), np.asarray(distance.au)


_RADIUS_KM = {"sun": 695700.0, "moon": 1737.4}


def crossings(
    body: str, rising: bool, start: Any, end: Any, place: tuple[float, float], bend: float
) -> Array:
    """When the upper edge of the Sun or Moon meets a sea-level horizon, as days of Terrestrial Time.

    `bend` is refraction at the horizon in arcminutes. The Moon's nearness is allowed for.
    """
    target, observer = _ephemeris()[body], _ephemeris()["earth"] + wgs84.latlon(*place)
    find = find_risings if rising else find_settings
    distance = observer.at(start).observe(target).distance().km
    edge = -bend / 60 - float(np.degrees(np.arcsin(_RADIUS_KM[body] / distance)))
    moments, real = find(observer, target, start, end, horizon_degrees=edge)
    return np.asarray(moments.tt[real])
