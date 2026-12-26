"""What the old books say of one chart. The engine picks the passages; data/readings.toml holds the words.

These are traditional statements, each with its source. None is a fact about a life. A reading's words are
given only when a Jyotishi has approved its rule (medhodya/rules). Of the others, users get the place in the
chart that the book speaks of, and the page.
"""

from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal, cast

from fastapi import APIRouter, Depends
from medhodya_engine import InvalidBirth, calculate
from medhodya_engine.readings import DashaKind, Lordship, Node, Outlook, Reading, Readings
from pydantic import AfterValidator, BaseModel, ConfigDict

from medhodya.knowledge import readings as words
from medhodya.knowledge.readings import BOOK, Area, Mark
from medhodya.limits import Limit
from medhodya.routes.charts import Birth, Dasha, explain, read, utc
from medhodya.routes.library import Book
from medhodya.rules import shown

router = APIRouter(tags=["readings"])
YEAR = timedelta(days=365.25)
PAST, COMING = 15 * YEAR, 10 * YEAR

Language = Literal["hi", "en"]
Kind = Literal["star", "sign", "rising", "with", "house", "seventh", "dasha"]
Moment = Annotated[datetime, AfterValidator(utc)]


class Asked(BaseModel):
    """Used for one calculation. It is not stored or logged."""

    model_config = ConfigDict(extra="forbid")
    birth: Birth
    language: Language


class Point(BaseModel):
    area: Area
    mark: Mark
    text: str
    comes: bool  # False when the book says that none of it comes, as for the good of a fallen planet


class Cited(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    verse: str
    page: int | None
    page_url: str


class Passage(BaseModel):
    """good and hard: how much of each the book says will come. certain: see Yoga."""

    kind: Kind
    planets: list[str]
    number: int | None  # of the Nakshatra, sign or house
    standing: str | None
    good: str | None
    hard: str | None
    certain: bool
    points: list[Point]
    partly: bool
    note: str | None
    quote: str | None
    cited: list[Cited]


class Ruler(BaseModel):
    """How a planet acts in its own period. Rahu and Ketu have a house and companions only."""

    kind: Outlook | None
    kind_certain: bool
    dasha: Passage | None
    houses: list[int]
    reasons: list[str]
    tone: Outlook | None
    companions: list[str]


class Period(BaseModel):
    lord: str
    start: Moment
    end: Moment
    running: bool
    periods: list["Period"]


class Report(BaseModel):
    rules_version: str
    has_birth_time: bool
    withheld: bool  # True: no words at all, because no rule that fits this chart is approved
    book: Book
    hidden: list[str]  # planets lost in the Sun's light
    passages: list[Passage]
    rulers: dict[str, Ruler]
    periods: list[Period]  # Mahadashas of the past 15 and next 10 years; Antardashas from now on


def _passage(found: Reading, language: Language) -> Passage:
    entry = words.entries()[found.rule]
    kind, number = words.place(found.rule)
    share = {"good": found.good, "hard": found.hard}
    return Passage(
        kind=cast(Kind, kind),
        planets=list(found.planets),
        number=number,
        standing=found.standing,
        good=found.good,
        hard=found.hard,
        certain=found.certain,
        points=[
            Point(area=p.area, mark=p.mark, text=p.text[language], comes=share.get(p.mark) != "none")
            for p in entry.points
        ],
        partly=entry.partly,
        note=entry.note[language] if entry.note else None,
        quote=entry.quote,
        cited=[Cited.model_validate(c) for c in entry.cited],
    )


def approved(rule: str) -> bool:
    return shown(f"{BOOK}.{rule}")


def _place_only(passage: Passage) -> Passage:
    """The place in the chart and the pages that speak of it, without what they say."""
    bare: dict[str, object] = {
        "standing": None,
        "good": None,
        "hard": None,
        "points": [],
        "note": None,
        "quote": None,
    }
    return passage.model_copy(update={**bare, "partly": False})


def _planet(name: str, kind: DashaKind, lord: Lordship | None, language: Language) -> Ruler:
    """Each part has a rule of its own, and is left out until that rule is approved."""
    named = approved("dasha-kind")
    lord = lord if shown("jataka-chandrika.lords") else None
    return Ruler(
        kind=kind.kind if named else None,
        kind_certain=kind.certain,
        dasha=_passage(Reading(f"{name}.dasha", (name,)), language) if approved(f"{name}.dasha") else None,
        houses=list(lord.houses) if lord else [],
        reasons=list(lord.reasons) if lord else [],
        tone=lord.tone if lord else None,
        companions=[],
    )


def _node(node: Node) -> Ruler:
    return Ruler(
        kind=None,
        kind_certain=True,
        dasha=None,
        houses=[node.house],
        reasons=[],
        tone=None,
        companions=list(node.companions),
    )


def _periods(dasha: Dasha, now: datetime) -> list[Period]:
    def within(periods: list, start: datetime, depth: int) -> list[Period]:  # type: ignore[type-arg]
        return [
            Period(
                lord=p.lord,
                start=p.start,
                end=p.end,
                running=p.start <= now < p.end,
                periods=within(p.periods, now, depth - 1) if depth else [],
            )
            for p in periods
            if p.start < now + COMING and p.end > start
        ]

    return within(dasha.periods, now - PAST, 1)


@router.post("/readings", dependencies=[Depends(Limit(30, work=0.1))])
def give_readings(asked: Asked) -> Report:
    try:
        chart = calculate(read(asked.birth))
    except InvalidBirth as problem:
        raise explain(problem) from None
    found: Readings = chart.readings
    passages = [
        passage if approved(r.rule) else _place_only(passage)
        for r in found.found
        for passage in (_passage(r, asked.language),)
    ]
    rulers = {p: _planet(p, k, found.lords.get(p), asked.language) for p, k in found.dashas.items()}
    rulers = {p: r for p, r in rulers.items() if r.kind or r.dasha or r.tone}
    if shown("jataka-chandrika.nodes"):
        rulers |= {p: _node(n) for p, n in found.nodes.items()}
    return Report(
        rules_version=found.rules_version,
        has_birth_time=chart.has_birth_time,
        book=Book.model_validate(words.book()),
        withheld=not rulers and not any(approved(r.rule) for r in found.found),
        hidden=list(found.hidden) if shown("surya-siddhanta.hidden") else [],
        passages=passages,
        rulers=rulers,
        periods=_periods(Dasha.model_validate(chart.dasha), datetime.now(UTC)) if chart.dasha else [],
    )
