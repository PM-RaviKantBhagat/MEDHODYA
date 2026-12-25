"""One birth chart: planets, Lagna, whole-sign houses, Nakshatra, Pada, D1, D9 and D10."""

import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from importlib.metadata import version

from medhodya_engine import astronomy, zodiac
from medhodya_engine.ashtakavarga import Ashtakavarga, ashtakavarga
from medhodya_engine.astronomy import EPHEMERIS_VERSION, PLANETS, Array, observe
from medhodya_engine.birth import BirthInput, resolve
from medhodya_engine.career import Career, career
from medhodya_engine.conventions import Conventions, load_conventions
from medhodya_engine.dasha import Dasha, vimshottari
from medhodya_engine.readings import Readings, hidden, readings
from medhodya_engine.shadbala import Shadbala, shadbala
from medhodya_engine.yogas import SEVEN, Signs, Yogas, yogas

ENGINE_VERSION = version("medhodya-engine")
TIMEZONE_DATABASE_VERSION = version("tzdata")


@dataclass(frozen=True)
class Position:
    """A planet or the Lagna.

    `varies` lists every value a field takes over the span the birth could have happened in, when there is
    more than one. If the birth time is unknown, such fields are None: there is no single answer to show.
    """

    longitude: float | None
    degree: float | None
    sign: int | None
    nakshatra: int | None
    pada: int | None
    d9: int | None
    d10: int | None
    house: int | None  # None when the birth time is unknown
    speed: float | None  # None for the Lagna
    retrograde: bool | None
    near_boundary: bool
    varies: dict[str, tuple[int, ...]]


@dataclass(frozen=True)
class Chart:
    engine_version: str
    ephemeris_version: str
    timezone_database_version: str
    convention_version: str
    ayanamsa: str
    ayanamsa_degrees: float
    house_system: str
    node_type: str
    input_hash: str
    utc: datetime  # the moment positions are given for; the middle of the day if the time is unknown
    utc_offset_seconds: int
    has_birth_time: bool
    ascendant: Position | None  # None when the birth time is unknown
    planets: dict[str, Position]
    dasha: Dasha | None  # None when the birth time does not settle it
    yogas: Yogas | None  # None when the birth time is unknown
    career: Career | None  # None when the birth time is unknown
    ashtakavarga: Ashtakavarga | None  # None when the birth time is unknown
    shadbala: (
        Shadbala | None
    )  # None when the birth time is unknown, or with settings from before the Panchang
    readings: Readings  # without a birth time, those that need no houses
    warnings: tuple[str, ...]

    def houses(self) -> dict[int, int]:
        """House number to sign. Empty when the birth time is unknown."""
        if self.ascendant is None or self.ascendant.sign is None:
            return {}
        return {h: (self.ascendant.sign + h - 2) % 12 + 1 for h in range(1, 13)}


def _values(longitude: float) -> dict[str, int]:
    return {
        "sign": zodiac.sign(longitude),
        "nakshatra": zodiac.nakshatra(longitude),
        "pada": zodiac.pada(longitude),
        "d9": zodiac.navamsa_sign(longitude),
        "d10": zodiac.dashamsa_sign(longitude),
    }


def _varying(span: list[dict[str, int]]) -> dict[str, tuple[int, ...]]:
    """Distinct values in the order they occur."""
    found = {f: tuple(dict.fromkeys(v[f] for v in span)) for f in span[0]}
    return {f: values for f, values in found.items() if len(values) > 1}


def _position(
    longitude: float,
    span: list[dict[str, int]],
    conventions: Conventions,
    known_time: bool,
    speed: float | None,
) -> Position:
    """`span` holds the stated moment first, then the whole span in order."""
    values: dict[str, int | None] = {"house": None, **span[0]}
    varies = _varying(span[1:] or span)
    settled = known_time or "pada" not in varies
    if not known_time:
        values |= dict.fromkeys(varies)
    return Position(
        longitude=longitude if settled else None,
        degree=zodiac.degree_in_sign(longitude) if settled else None,
        speed=speed,
        retrograde=None if speed is None else speed < 0,
        near_boundary=zodiac.distance_to_edge(longitude) < conventions.boundary_arcseconds,
        varies=varies,
        **values,
    )


def _sample(stated: datetime, earliest: datetime, latest: datetime, step: timedelta) -> list[datetime]:
    """The stated moment first, then the whole span in order, both ends included."""
    if earliest == latest:
        return [stated]
    count = max(1, -(-(latest - earliest) // step))
    return [stated, *(earliest + (latest - earliest) * i / count for i in range(count + 1))]


def _hash(birth: BirthInput) -> str:
    content = {**asdict(birth), "birth_date": birth.birth_date.isoformat()}
    content["local_time"] = birth.local_time.isoformat() if birth.local_time else None
    return hashlib.sha256(json.dumps(content, sort_keys=True).encode()).hexdigest()


def calculate(birth: BirthInput, conventions: Conventions | None = None) -> Chart:
    rules = conventions or load_conventions()
    moment = resolve(birth)
    known_time = birth.local_time is not None
    # With a time, the fast-moving Lagna sets the step. Without one there is no Lagna, and the Moon does.
    step = timedelta(minutes=1 if known_time else 10)
    moments = _sample(moment.utc, moment.earliest, moment.latest, step)
    sky = observe(moments, birth.latitude, birth.longitude, rules)

    rising = [_values(float(x)) for x in sky.ascendant]

    def place(longitudes: Array, speed: float | None, planet: bool) -> Position:
        span = [_values(float(x)) for x in longitudes]
        if known_time and planet:
            for values, lagna in zip(span, rising, strict=True):
                values["house"] = zodiac.house(values["sign"], lagna["sign"])
        return _position(float(longitudes[0]), span, rules, known_time, speed)

    planets = {p: place(sky.longitudes[p], float(sky.speeds[p][0]), True) for p in PLANETS}
    ascendant = place(sky.ascendant, None, False) if known_time else None
    dasha = None
    if known_time and rules.dasha_year_days is not None:
        dasha = vimshottari(moments, [float(x) for x in sky.longitudes["moon"]], rules.dasha_year_days)
    found = work = points = strengths = None
    if known_time:
        signs = {p: [zodiac.sign(float(x)) for x in sky.longitudes[p]] for p in SEVEN}
        d9 = {p: [zodiac.navamsa_sign(float(x)) for x in sky.longitudes[p]] for p in SEVEN}
        span = [Signs(r["sign"], {p: signs[p][i] for p in SEVEN}) for i, r in enumerate(rising)]
        found = yogas(span)
        points = ashtakavarga(span)
        strengths = shadbala(
            {p: float(sky.longitudes[p][0]) for p in SEVEN},
            float(sky.ascendant[0]),
            moment.utc,
            moment.utc_offset_seconds,
            (birth.latitude, birth.longitude),
            rules,
            certain=moment.earliest == moment.latest,
        )
        work = career([(s, {p: d9[p][i] for p in SEVEN}) for i, s in enumerate(span)])
    lost = hidden(
        astronomy.times(moments[:1]).tt, {p: float(sky.speeds[p][0]) for p in SEVEN}, birth.latitude
    )
    passages = readings(
        [
            (r["sign"] if known_time else None, {p: float(sky.longitudes[p][i]) for p in PLANETS})
            for i, r in enumerate(rising)
        ],
        lost,
    )
    return Chart(
        engine_version=ENGINE_VERSION,
        ephemeris_version=EPHEMERIS_VERSION,
        timezone_database_version=TIMEZONE_DATABASE_VERSION,
        convention_version=rules.version,
        ayanamsa=rules.ayanamsa,
        ayanamsa_degrees=float(sky.ayanamsa[0]),
        house_system=rules.house_system,
        node_type=rules.node_type,
        input_hash=_hash(birth),
        utc=moment.utc,
        utc_offset_seconds=moment.utc_offset_seconds,
        has_birth_time=known_time,
        ascendant=ascendant,
        planets=planets,
        dasha=dasha,
        yogas=found,
        career=work,
        ashtakavarga=points,
        shadbala=strengths,
        readings=passages,
        warnings=moment.warnings,
    )
