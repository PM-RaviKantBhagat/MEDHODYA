"""Puts together a report on one chart, in thirteen parts. Used by the reports and by the Companion.

Every position and date is the engine's. Every sentence about a person is an approved rule's. When no rule is
approved, the report says what was found in the chart and what is still missing, and stops there. No AI is
used, nothing leaves the server, and nothing about the birth is kept.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Literal

from medhodya_engine import BirthInput, calculate
from medhodya_engine.astronomy import PLANETS
from medhodya_engine.chart import Chart, Position
from medhodya_engine.dasha import Period
from medhodya_engine.matching import LORDS, Match, match
from medhodya_engine.transits import transits
from medhodya_engine.vargas import UNSOURCED, Vargas, vargas

from medhodya import rules
from medhodya.knowledge import library, readings, retrieve
from medhodya.knowledge.readings import BOOK
from medhodya.predict.topics import HOUSES_AT, LOOK, Look, Topic, Years
from medhodya.rules import Rule

REPORT_VERSION = "report-2026.1"  # change what a report holds only under a new version
YEAR = timedelta(days=365.25)
PAST = 15
SLOW = ("jupiter", "saturn", "rahu", "ketu")  # the rest change sign too often to list by the year
EVIDENCE = 3

Language = Literal["hi", "en"]
Limit = Literal[
    "time_unknown", "time_rough", "vargas_withheld", "vargas_missing", "strength_not_weighed",
    "no_rules_approved", "some_rules_waiting", "partner_missing", "not_science",
]  # fmt: skip


@dataclass(frozen=True, slots=True)
class Birth:
    accuracy: str
    uncertainty_minutes: int | None
    has_time: bool
    shift_days: float | None  # how far a rough time can move the Dasha dates
    warnings: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Conventions:
    engine_version: str
    ephemeris_version: str
    timezone_database_version: str
    convention_version: str
    ayanamsa: str
    ayanamsa_degrees: float
    house_system: str
    node_type: str
    timezone: str
    dasha_year_days: float | None
    input_hash: str
    calculated_at: datetime


@dataclass(frozen=True, slots=True)
class Placement:
    planet: str
    sign: int | None
    house: int | None
    nakshatra: int | None
    d9: int | None
    d10: int | None
    retrograde: bool | None
    certain: bool


@dataclass(frozen=True, slots=True)
class House:
    house: int
    sign: int
    lord: str
    occupants: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Division:
    division: int
    ascendant: int
    planets: dict[str, int]
    sensitive: bool


@dataclass(frozen=True, slots=True)
class Statement:
    """One line of an approved rule."""

    rule: str
    mark: str
    text: str
    planets: tuple[str, ...]
    certain: bool


@dataclass(frozen=True, slots=True)
class Applied:
    """A rule whose condition this chart meets. Its words are here only when it is approved."""

    id: str
    version: int
    tradition: str
    category: str
    kind: str
    planets: tuple[str, ...]
    number: int | None
    status: str
    approved: bool
    certain: bool
    reviewer: str | None
    exceptions: tuple[str, ...]
    contradictions: tuple[str, ...]
    source: str
    verse: str
    page: int | None
    page_url: str | None


@dataclass(frozen=True, slots=True)
class Evidence:
    """A passage on where to look, as printed. It is not about the person."""

    book: library.Book
    page: int | None
    page_url: str
    text: str


@dataclass(frozen=True, slots=True)
class Span:
    level: Literal[1, 2, 3]
    lord: str
    start: datetime
    end: datetime
    running: bool


@dataclass(frozen=True, slots=True)
class Transit:
    at: datetime
    planet: str
    sign: int
    retrograde: bool
    from_moon: int | None
    from_lagna: int | None


@dataclass(frozen=True, slots=True)
class Review:
    status: Literal["none_approved", "partly_approved", "approved", "no_rules"]
    approved: int
    waiting: int
    reviewers: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Report:
    topic: Topic
    years: int | None
    birth: Birth
    conventions: Conventions
    lagna: int | None
    lagna_d9: int | None
    placements: tuple[Placement, ...]
    houses: tuple[House, ...]
    divisions: tuple[Division, ...]
    divisions_withheld: tuple[int, ...]
    rules: tuple[Applied, ...]
    evidence: tuple[Evidence, ...]
    supporting: tuple[Statement, ...]
    conflicting: tuple[Statement, ...]
    interpretation: tuple[Statement, ...]
    periods: tuple[Span, ...]
    transits: tuple[Transit, ...]
    match: Match | None
    limits: tuple[Limit, ...]
    review: Review
    report_version: str


def _placement(name: str, p: Position) -> Placement:
    open_ = bool(p.varies)
    return Placement(name, p.sign, p.house, p.nakshatra, p.d9, p.d10, p.retrograde, not open_)


def _houses(chart: Chart, wanted: Sequence[int]) -> tuple[House, ...]:
    if chart.ascendant is None or "sign" in chart.ascendant.varies:
        return ()
    signs = chart.houses()
    return tuple(
        House(h, signs[h], LORDS[signs[h] - 1], tuple(p for p in PLANETS if chart.planets[p].house == h))
        for h in wanted
    )


def _spans(chart: Chart, start: datetime, end: datetime, now: datetime, depth: int) -> tuple[Span, ...]:
    """Mahadashas, Antardashas and, for the shortest spans, Pratyantars that touch start to end."""
    found: list[Span] = []

    def walk(periods: Sequence[Period], level: Literal[1, 2, 3]) -> None:
        for p in periods:
            began, ended = p.start.replace(tzinfo=UTC), p.end.replace(tzinfo=UTC)
            if began < end and ended > start:
                found.append(Span(level, p.lord, began, ended, began <= now < ended))
                if level < depth:
                    walk(p.periods, 2 if level == 1 else 3)

    walk(chart.dasha.periods if chart.dasha else (), 1)
    return tuple(found)


def _transits(chart: Chart, moments: Sequence[datetime]) -> tuple[Transit, ...]:
    found = []
    for i, at in enumerate(moments):
        sky = transits(chart, at)
        for name, t in sky.planets.items():
            if i == 0 or name in SLOW:
                found.append(Transit(at, name, t.sign, t.retrograde, t.from_moon, t.from_lagna))
    return tuple(found)


def _applied(rule: Rule, planets: tuple[str, ...], certain: bool) -> Applied:
    source, condition = rule.passages[0], rule.condition
    person = rules.reviewers().get(rule.reviewer or "")
    return Applied(
        id=rule.id,
        version=rule.version,
        tradition=rule.tradition,
        category=rule.category,
        kind=condition.get("kind", condition["rule"]),
        planets=planets,
        number=condition.get("number"),
        status=rule.status,
        approved=rules.shown(rule.id),
        certain=certain,
        reviewer=rule.reviewer if person and person.public else None,
        exceptions=rule.exceptions,
        contradictions=rule.contradictions,
        source=str(rule.edition["title"]),
        verse=str(source["verse"]),
        page=source.get("page"),
        page_url=source.get("url"),
    )


def _meets(
    chart: Chart, topic: Topic, look: Look
) -> list[tuple[Rule, tuple[str, ...], bool, dict[str, str]]]:
    """Rules on this topic that the chart meets, as the engine found them: rule, planets, sure, and shares."""
    known = rules.rules()
    lords = {h.lord for h in _houses(chart, look.houses)}
    found = []
    for r in chart.readings.found:
        rule, entry = known[f"{BOOK}.{r.rule}"], readings.entries()[r.rule]
        about = any(p.area in look.areas for p in entry.points)
        placed = rule.condition["kind"] in ("house", "seventh") and (
            rule.condition["number"] in look.houses or bool(lords & set(r.planets))
        )
        if topic == "chart" or about or placed:
            found.append((rule, r.planets, r.certain, {"good": r.good or "", "hard": r.hard or ""}))
    if topic in ("dasha", "timeline", "outlook"):
        found += [(known[f"{BOOK}.{p}.dasha"], (p,), True, {}) for p in chart.readings.dashas if chart.dasha]
    if topic == "career" and chart.career:
        found += [(known[f"{BOOK}.work.{s.kind}"], (s.planet,), s.certain, {}) for s in chart.career.sources]
    if topic in ("chart", "marriage") and chart.yogas:
        for y in chart.yogas.found:
            yoga = known.get(f"yoga.{y.name}")
            if yoga and (topic == "chart" or yoga.category == "marriage"):
                found.append((yoga, tuple(y.planets), y.certain, {}))
    return found


def _own_lines(rule: Rule, planets: tuple[str, ...]) -> list[dict[str, str]]:
    """The two career rules have a line for each planet ("Mars: ..."). Only those of the chart's own apply."""
    if rule.category != "career" or len(rule.interpretation) == 1:
        return list(rule.interpretation)
    return [line for line in rule.interpretation if line["en"].partition(":")[0].lower() in planets]


def _statements(
    found: list[tuple[Rule, tuple[str, ...], bool, dict[str, str]]], look: Look, language: Language
) -> tuple[Statement, ...]:
    """Lines of approved rules only. A share of "none" means the book says that this side does not come."""
    said = []
    for rule, planets, certain, shares in found:
        if not rules.shown(rule.id):
            continue
        for line in _own_lines(rule, planets):
            about = not look.areas or line["area"] in look.areas or rule.category != "nature"
            if about and shares.get(line["mark"]) != "none":
                said.append(Statement(rule.id, line["mark"], line[language], planets, certain))
    return tuple(said)


def _evidence(topic: Topic, look: Look) -> tuple[Evidence, ...]:
    found: dict[str, Evidence] = {}
    if look.houses:
        book = library.books()[HOUSES_AT.book]
        url = library.page_url(book, HOUSES_AT.scan)
        found[url] = Evidence(book, library.printed_page(book, HOUSES_AT.scan), url, HOUSES_AT.quote)
    for hit in retrieve.retrieve(look.search, "jyotish", EVIDENCE):
        found.setdefault(hit.page_url, Evidence(hit.book, hit.page, hit.page_url, hit.text))
    return tuple(found.values())[:EVIDENCE]


def _divisions(topic: Topic, chart: Chart, other: Vargas) -> tuple[Division, ...]:
    if topic != "chart":
        return ()
    return tuple(Division(n, v.ascendant, dict(v.planets), v.sensitive) for n, v in other.charts.items())


def _review(applied: Sequence[Applied]) -> Review:
    approved = [a for a in applied if a.approved]
    waiting = len(applied) - len(approved)
    status: Literal["none_approved", "partly_approved", "approved", "no_rules"]
    if not applied:
        status = "no_rules"
    elif not approved:
        status = "none_approved"
    else:
        status = "partly_approved" if waiting else "approved"
    # Only people who agreed to be named: see _applied.
    names = {rules.reviewers()[a.reviewer].name for a in approved if a.reviewer in rules.reviewers()}
    return Review(status, len(approved), waiting, tuple(sorted(names)))


def build(
    birth: BirthInput,
    topic: Topic,
    language: Language,
    years: Years | None = None,
    partner: BirthInput | None = None,
    now: datetime | None = None,
) -> Report:
    """Raises InvalidBirth, as the engine does."""
    now = now or datetime.now(UTC)
    chart, look = calculate(birth), LOOK[topic]
    if topic == "outlook":
        years = years or 1
    other = vargas(birth)

    if topic == "timeline":
        start, end = now - PAST * YEAR, now
    else:
        start, end = now, now + (years * YEAR if years else timedelta(seconds=1))
    # A year holds a few Pratyantars; ten years would hold about a hundred.
    depth = 3 if (years or 0) <= 1 and topic != "timeline" else 2
    moments = [now, *(now + n * YEAR for n in range(1, (years or 0) + 1))] if topic != "timeline" else []

    found = _meets(chart, topic, look)
    applied = tuple(_applied(rule, planets, certain) for rule, planets, certain, _ in found)
    said = _statements(found, look, language)
    review = _review(applied)

    rough = birth.accuracy == "approximate"
    checks: tuple[tuple[Limit, bool], ...] = (
        ("time_unknown", not chart.has_birth_time),
        ("time_rough", rough),
        ("vargas_withheld", topic == "chart" and bool(other.withheld)),
        ("vargas_missing", topic == "chart"),
        ("strength_not_weighed", bool(applied)),
        ("no_rules_approved", review.status in ("none_approved", "no_rules")),
        ("some_rules_waiting", review.status == "partly_approved"),
        ("partner_missing", topic == "marriage" and partner is None),
        ("not_science", True),
    )
    lagna = chart.ascendant
    return Report(
        topic=topic,
        years=PAST if topic == "timeline" else years,
        birth=Birth(
            birth.accuracy,
            birth.uncertainty_minutes if rough else None,
            chart.has_birth_time,
            chart.dasha.shift_days if chart.dasha and rough else None,
            tuple(chart.warnings),
        ),
        conventions=Conventions(
            engine_version=chart.engine_version,
            ephemeris_version=chart.ephemeris_version,
            timezone_database_version=chart.timezone_database_version,
            convention_version=chart.convention_version,
            ayanamsa=chart.ayanamsa,
            ayanamsa_degrees=chart.ayanamsa_degrees,
            house_system=chart.house_system,
            node_type=chart.node_type,
            timezone=birth.timezone,
            dasha_year_days=chart.dasha.year_days if chart.dasha else None,
            input_hash=chart.input_hash,
            calculated_at=now,
        ),
        lagna=lagna.sign if lagna and "sign" not in lagna.varies else None,
        lagna_d9=lagna.d9 if lagna and "d9" not in lagna.varies else None,
        placements=tuple(_placement(name, p) for name, p in chart.planets.items()),
        houses=_houses(chart, look.houses),
        divisions=_divisions(topic, chart, other),
        divisions_withheld=(*other.withheld, *UNSOURCED) if topic == "chart" else (),
        rules=applied,
        evidence=_evidence(topic, look),
        supporting=tuple(s for s in said if s.mark == "good"),
        conflicting=tuple(s for s in said if s.mark == "hard"),
        interpretation=said,
        periods=_spans(chart, start, end, now, depth),
        transits=_transits(chart, moments) if moments else (),
        match=match(birth, partner) if partner else None,
        limits=tuple(limit for limit, holds in checks if holds),
        review=review,
        report_version=REPORT_VERSION,
    )
