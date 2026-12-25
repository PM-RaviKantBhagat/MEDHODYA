"""Muhurat: times over a range of days when the Panchang rules for an occasion all hold.

Rules, pages and open questions: docs/RULE_SOURCES.md, "Muhurat". Only what the calendar decides is checked.
The rising sign, the birth stars of the people taking part and the finer marriage faults are not.
"""

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

import numpy as np

from medhodya_engine import astronomy
from medhodya_engine.astronomy import Array
from medhodya_engine.birth import FIRST_YEAR, LAST_YEAR, POLAR_LIMIT, InvalidBirth, _to_utc, _zone
from medhodya_engine.conventions import Conventions, load_conventions
from medhodya_engine.panchang import LunarMonth, Span, _moments, _month, _spans, karana_name

RULES_VERSION = "muhurat-2026.1"  # change the rules only under a new version
MOST_DAYS = 92
SHORTEST = timedelta(minutes=24)  # one ghati. Shorter times are left out
_LONGEST = 30 / 24

# Nakshatras, 1 to 27 from Ashwini. Muhurta Chintamani 2.2 to 2.8.
FIXED = frozenset({4, 12, 21, 26})
MOVING = frozenset({7, 15, 22, 23, 24})
FIERCE = frozenset({2, 10, 11, 20, 25})
QUICK = frozenset({1, 8, 13})
GENTLE = frozenset({5, 14, 17, 27})

RIKTA = frozenset({4, 9, 14})
BENEFIC_DAYS = frozenset({2, 4, 5, 6})  # 1 is Sunday
VISHTI = 7
NORTHWARD = frozenset({10, 11, 12, 1, 2, 3})  # the Sun from Makara to Mithuna

# How much of a Yoga is avoided, in ghatis from its start. 1.34 and 1.35. Parigha's first half is below.
YOGA_GHATIS = {1: 3, 15: 3, 9: 5, 10: 6, 6: 6, 13: 9}
PARIGHA, WHOLE_YOGAS = 19, (17, 27)
# The same for the Tithis called pakshrandhra, when the rest must be used. 1.36.
TITHI_GHATIS = {4: 8, 6: 9, 8: 14, 9: 25, 12: 10, 14: 5}
# Sixteenths of the daylight to avoid, Sunday first. 1.38 and 1.39.
BAD_SIXTEENTHS = (
    (6, 7, 8, 10, 14), (4, 6, 8, 9, 12, 13, 14), (2, 3, 4, 6, 10), (2, 4, 8, 9, 10, 14),
    (2, 6, 12, 14, 15, 16), (4, 5, 6, 9, 10, 12, 14), (1, 2, 8, 10, 11, 12),
)  # fmt: skip

# Vedha: a planet in the second star spoils the first. 6.54. Rohini's partner is Abhijit.
VEDHA = {5: 21, 21: 5, 13: 26, 26: 13, 19: 7, 17: 2, 10: 22, 27: 12, 12: 27, 15: 24}
ABHIJIT = (276 + 2 / 3, 280 + 8 / 9)
_PLANETS = ("sun", "mars", "mercury", "jupiter", "venus", "saturn", "rahu", "ketu")


@dataclass(frozen=True)
class Occasion:
    nakshatras: frozenset[int]
    tithis: frozenset[int]  # 1 to 14 in either half, 15 the full moon. The new moon is never used
    weekdays: frozenset[int]
    sun_signs: frozenset[int] | None = None
    months: frozenset[int] | None = None  # Purnimanta, from Chaitra
    last_dark: int = 14  # the last Tithi of the dark half that is used
    needs_visible: bool = False  # not while Jupiter or Venus is set, young or old
    any_month: bool = False  # Adhika and Kshaya months do no harm to a rite done at its own time
    no_sankranti: bool = False
    at_night: bool = False
    vedha: bool = False


def _without(*tithis: int) -> frozenset[int]:
    return frozenset(range(1, 16)) - set(tithis)


_LEARNING = frozenset({2, 3, 5, 6, 10, 11, 12})
OCCASIONS = {
    "marriage": Occasion(  # 6.13, 6.53, 6.54
        frozenset({4, 5, 10, 12, 13, 15, 17, 19, 21, 26, 27}), _without(*RIKTA), BENEFIC_DAYS,
        sun_signs=frozenset({3, 11, 2, 8, 10, 1}), needs_visible=True, at_night=True, vedha=True,
    ),
    "griha_pravesh": Occasion(  # 13.1 and 13.4
        GENTLE | FIXED, _without(*RIKTA), frozenset({2, 4, 5, 6, 7}),
        sun_signs=NORTHWARD, months=frozenset({11, 12, 2, 3}), last_dark=10, needs_visible=True,
    ),
    "shop": Occasion(GENTLE | FIXED | QUICK, _without(*RIKTA), frozenset({1, 2, 4, 5, 6, 7})),  # 2.17
    "naming": Occasion(  # 5.11
        GENTLE | FIXED | QUICK | MOVING, _without(*RIKTA, 15), BENEFIC_DAYS,
        any_month=True, no_sankranti=True,
    ),
    "first_food": Occasion(  # 5.17
        GENTLE | FIXED | QUICK | MOVING, _without(*RIKTA, 1, 6, 11, 8, 12), BENEFIC_DAYS, any_month=True,
    ),
    "mundan": Occasion(  # 5.29
        (GENTLE - {17}) | {18} | MOVING | QUICK, _without(*RIKTA, 1, 6, 8, 12, 15), BENEFIC_DAYS,
        sun_signs=NORTHWARD, months=frozenset(range(2, 13)), needs_visible=True, no_sankranti=True,
    ),
    "first_letters": Occasion(  # 5.37
        QUICK | {22, 15, 27, 7, 6, 14, 17}, _LEARNING, BENEFIC_DAYS, sun_signs=NORTHWARD,
    ),
    "studies": Occasion(  # 5.38
        frozenset({5, 6, 7, 13, 14, 15, 22, 23, 24, 1, 19, 11, 20, 25, 8, 9}), _LEARNING,
        frozenset({1, 4, 5, 6}),
    ),
}  # fmt: skip


@dataclass(frozen=True)
class Good:
    """One time that passes. The Tithi and Nakshatra do not change within it."""

    start: datetime
    end: datetime
    tithi: int  # 1 to 30
    nakshatra: int


@dataclass(frozen=True)
class Day:
    date: date
    weekday: int
    sunrise: datetime
    sunset: datetime
    times: tuple[Good, ...]
    cautions: tuple[str, ...]  # what some books or regions also avoid


@dataclass(frozen=True)
class Closed:
    """Days in a row shut out by the season, the month or a planet near the Sun, whatever their Panchang."""

    reason: str  # sun_sign, month, adhika, kshaya, jupiter, venus
    first: date
    last: date


@dataclass(frozen=True)
class Muhurat:
    rules_version: str
    convention_version: str
    occasion: str
    days: tuple[Day, ...]  # only those with a time
    closed: tuple[Closed, ...]


Range = tuple[datetime, datetime]


def _cut(found: list[Range], bad: Range) -> list[Range]:
    kept = []
    for start, end in found:
        if bad[1] <= start or bad[0] >= end:
            kept.append((start, end))
            continue
        if start < bad[0]:
            kept.append((start, bad[0]))
        if bad[1] < end:
            kept.append((bad[1], end))
    return kept


def _ghatis(span: Span, count: float) -> Range:
    """The first `count` sixtieths of a Tithi or Yoga, whose length is taken as sixty ghatis."""
    return span.start, span.start + (span.end - span.start) * count / 60


# Surya Siddhanta 9.6 to 9.8: degrees of rising or setting time between the planet and the Sun.
JUPITER_SEEN = 11
VENUS_SEEN_NEAR, VENUS_SEEN_FAR = 8, 10
# Days of old age before setting and of childhood after rising, by where it happens. 5.27.
_OLD = {"jupiter": {"east": 15, "west": 15}, "venus": {"east": 15, "west": 5}}
_YOUNG = {"jupiter": {"east": 15, "west": 15}, "venus": {"east": 3, "west": 10}}
_SEARCH = 16  # days either side, enough for the longest of these


def hidden(planet: str, tt: Array, latitude: float) -> Array:
    """For each of a run of days: is the planet set in the Sun's light, too old or too young?"""
    sun_ra, sun_dec, _ = astronomy.equatorial("sun", tt)
    ra, dec, distance = astronomy.equatorial(planet, tt)
    tilt = np.tan(np.radians(latitude))

    def gained(declination: Array) -> Array:
        return np.asarray(np.degrees(np.arcsin(np.clip(tilt * np.tan(np.radians(declination)), -1, 1))))

    ahead = (ra - sun_ra + 180) % 360 - 180
    evening = ahead + gained(dec) - gained(sun_dec)  # how long after the Sun it sets
    morning = -ahead + gained(dec) - gained(sun_dec)  # how long before the Sun it rises
    limit: Array | int = JUPITER_SEEN
    if planet == "venus":
        limit = np.where(distance < 1, VENUS_SEEN_NEAR, VENUS_SEEN_FAR)
    seen = np.maximum(evening, morning) >= limit
    side = np.where(evening > morning, "west", "east")
    shut = ~seen
    for i in range(1, len(tt)):
        if seen[i - 1] and not seen[i]:
            shut[max(0, i - _OLD[planet][side[i - 1]]) : i] = True
        if seen[i] and not seen[i - 1]:
            shut[i : i + _YOUNG[planet][side[i]]] = True
    return np.asarray(shut)


def _months(tithis: tuple[Span, ...], rules: Conventions) -> dict[datetime, LunarMonth]:
    """The lunar month of each Tithi, by the Tithi's start. It changes only after a new or a full moon."""
    found: dict[datetime, LunarMonth] = {}
    month = None
    for t in tithis:
        if month is None or t.number in (1, 16):
            month = _month(float(astronomy.times([t.start + (t.end - t.start) / 2]).tt[0]), t.number, rules)
        found[t.start] = month
    return found


def _overlap(spans: tuple[Span, ...], start: datetime, end: datetime) -> Iterator[Span]:
    return (s for s in spans if s.end > start and s.start < end)


def _runs(days: list[date], reasons: list[set[str]]) -> tuple[Closed, ...]:
    found = []
    for reason in ("sun_sign", "month", "adhika", "kshaya", "jupiter", "venus"):
        first: date | None = None
        for i, day in enumerate(days):
            if reason in reasons[i]:
                first = first or day
                if i + 1 == len(days) or reason not in reasons[i + 1]:
                    found.append(Closed(reason, first, day))
                    first = None
    return tuple(sorted(found, key=lambda c: c.first))


def _pierced(goods: list[tuple[int, Good]], rules: Conventions) -> set[int]:
    """Which of these times have a planet in the star that spoils theirs, at the start or the end."""
    if not goods:
        return set()
    at = astronomy.times([m for _, g in goods for m in (g.start, g.end)])
    where = astronomy.longitudes(at, rules, _PLANETS)
    bad = set()
    for i, (_, good) in enumerate(goods):
        for name in _PLANETS:
            for x in where[name][2 * i : 2 * i + 2]:
                if good.nakshatra == 4:
                    hit = ABHIJIT[0] <= x < ABHIJIT[1]
                else:
                    hit = int(x * 27 / 360) + 1 == VEDHA[good.nakshatra]
                if hit:
                    bad.add(i)
    return bad


def muhurat(
    occasion: str,
    first: date,
    days: int,
    latitude: float,
    longitude: float,
    timezone: str,
    conventions: Conventions | None = None,
) -> Muhurat:
    rule = OCCASIONS[occasion]
    rules = conventions or load_conventions()
    if rules.refraction_arcminutes is None:
        raise ValueError(f"settings {rules.version} came before the Panchang")
    if not 1 <= days <= MOST_DAYS:
        raise ValueError(f"ask for 1 to {MOST_DAYS} days")
    # The day after the last is needed too, so the very end of the calendar is out of reach.
    if first.year < FIRST_YEAR or first > date(LAST_YEAR, 12, 31) - timedelta(days=days):
        raise InvalidBirth("date_out_of_range", f"year must be {FIRST_YEAR} to {LAST_YEAR}")
    if abs(latitude) > POLAR_LIMIT or not -180 <= longitude <= 180:
        raise InvalidBirth("polar_latitude", "sunrise fails on some days this far north or south")
    zone, here, bend = _zone(timezone), (latitude, longitude), rules.refraction_arcminutes
    calendar = [first + timedelta(days=n) for n in range(days + 1)]
    begin, finish = (_to_utc(datetime.combine(d, time()), zone) for d in (first, calendar[-1]))
    window = astronomy.times([begin, finish + timedelta(hours=28)])
    risings = astronomy.crossings("sun", True, window[0], window[1], here, bend)
    settings = astronomy.crossings("sun", False, window[0], window[1], here, bend)
    settings = settings[settings > risings[0]] if len(risings) else settings
    if len(risings) < days + 1 or len(settings) < days:
        raise InvalidBirth("no_sunrise", "the Sun does not rise and set here on every one of these days")
    rise, dusk = _moments(risings), _moments(settings)
    sunrises = [rise[0] - (rise[1] - rise[0]), *rise]  # and the day before, near enough

    def sun(tt: Array) -> Array:
        return astronomy.sun_and_moon(tt, rules)[0]

    def moon(tt: Array) -> Array:
        return astronomy.sun_and_moon(tt, rules)[1]

    def mixed(sign: int) -> Callable[[Array], Array]:
        def angle(tt: Array) -> Array:
            s, m = astronomy.sun_and_moon(tt, rules)
            return np.asarray((m + sign * s) % 360)

        return angle

    start, end = float(risings[0]), float(risings[days])
    star = 360 / 27
    tithis = _spans(mixed(-1), 12, 30, start, end, _LONGEST)
    stars = _spans(moon, star, 27, start, end, _LONGEST)
    yogas = _spans(mixed(1), star, 27, start, end, _LONGEST)
    halves = _spans(mixed(-1), 6, 60, start, end, _LONGEST)
    signs = _spans(sun, 30, 12, start, end, 33)
    months = _months(tithis, rules)

    shut: list[Range] = [_ghatis(y, YOGA_GHATIS[y.number]) for y in yogas if y.number in YOGA_GHATIS]
    shut += [_ghatis(y, 30) for y in yogas if y.number == PARIGHA]
    shut += [(y.start, y.end) for y in yogas if y.number in WHOLE_YOGAS]
    shut += [(k.start, k.end) for k in halves if karana_name(k.number) == VISHTI]
    for t in tithis:
        within = (t.number - 1) % 15 + 1
        if within in TITHI_GHATIS:
            shut.append(_ghatis(t, TITHI_GHATIS[within]))

    span = np.arange(-_SEARCH, days + _SEARCH, dtype=np.float64) + start
    planets = {p: hidden(p, span, latitude)[_SEARCH : _SEARCH + days] for p in ("jupiter", "venus")}
    jupiter = astronomy.longitudes(astronomy.at_tt(risings[:days]), rules, ("jupiter",))["jupiter"]

    reasons: list[set[str]] = []
    goods: list[tuple[int, Good]] = []
    cautions: list[tuple[str, ...]] = []
    for i, day in enumerate(calendar[:days]):
        weekday = day.isoweekday() % 7 + 1
        last = rise[i + 1] if rule.at_night else dusk[i]
        at_sunrise = next(_overlap(tithis, rise[i], rise[i] + timedelta(seconds=1)))
        month = months[at_sunrise.start]
        sun_sign = next(_overlap(signs, rise[i], rise[i] + timedelta(seconds=1))).number
        why: set[str] = set()
        if rule.sun_signs and sun_sign not in rule.sun_signs:
            why.add("sun_sign")
        if rule.months and month.purnimanta not in rule.months:
            why.add("month")
        if not rule.any_month:
            why |= {name for name in ("adhika", "kshaya") if getattr(month, name)}
        out = [p for p in ("jupiter", "venus") if planets[p][i]]
        if rule.needs_visible:
            why |= set(out)
        reasons.append(why)
        sign = int(jupiter[i] // 30) + 1
        also = [] if rule.needs_visible or rule.any_month else [f"{p}_hidden" for p in out]
        if rule.needs_visible:
            also += [name for n, name in ((5, "jupiter_simha"), (10, "jupiter_makara")) if sign == n]
            also += ["jupiter_with_sun"] if sign == sun_sign else []
        cautions.append(tuple(also))

        if weekday not in rule.weekdays or (rule.needs_visible and out):
            continue
        if rule.no_sankranti and any(rise[i] <= s.start < rise[i + 1] for s in signs):
            continue
        sixteenth = (dusk[i] - rise[i]) / 16
        bad = [(rise[i] + sixteenth * (n - 1), rise[i] + sixteenth * n) for n in BAD_SIXTEENTHS[weekday - 1]]
        for t in _overlap(tithis, rise[i], last):
            within, dark = (t.number - 1) % 15 + 1, t.number > 15
            if within not in rule.tithis or t.number == 30 or (dark and within > rule.last_dark):
                continue
            # A Tithi with no sunrise in it is dropped (kshaya); one with two is repeated (vriddhi).
            if sum(t.start <= r < t.end for r in sunrises) != 1:
                continue
            of = months[t.start]
            if (rule.months and of.purnimanta not in rule.months) or (
                not rule.any_month and (of.adhika or of.kshaya)
            ):
                continue
            for n in _overlap(stars, max(t.start, rise[i]), min(t.end, last)):
                if n.number not in rule.nakshatras:
                    continue
                for s in _overlap(signs, rise[i], last):
                    if rule.sun_signs and s.number not in rule.sun_signs:
                        continue
                    # In Mithuna a marriage waits for the first ten days of bright Ashadha. 6.13.
                    if occasion == "marriage" and s.number == 3 and not (of.amanta == 4 and t.number <= 10):
                        continue
                    left = [(max(t.start, n.start, s.start, rise[i]), min(t.end, n.end, s.end, last))]
                    for part in shut + bad:
                        left = _cut(left, part)
                    goods += [(i, Good(a, b, t.number, n.number)) for a, b in left if b - a >= SHORTEST]
    if rule.vedha:
        spoiled = _pierced(goods, rules)
        goods = [g for i, g in enumerate(goods) if i not in spoiled]
    found = []
    for i, day in enumerate(calendar[:days]):
        here_now = sorted((g for n, g in goods if n == i), key=lambda g: g.start)
        if here_now:
            weekday = day.isoweekday() % 7 + 1
            found.append(Day(day, weekday, rise[i], dusk[i], tuple(here_now), cautions[i]))
    return Muhurat(RULES_VERSION, rules.version, occasion, tuple(found), _runs(calendar[:days], reasons))
