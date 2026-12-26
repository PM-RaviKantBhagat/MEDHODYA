"""The reviewer's desk. Reading is open: the rules are in our public code, and none of this is about a person.

A decision made at the desk changes nothing here. It is saved as a file, and scripts/apply_review.py checks
and adds it, with a person's name from reviewers.toml, in a change that the founder can see.
"""

from typing import Any

from fastapi import APIRouter, Depends
from medhodya_engine import InvalidBirth, calculate
from pydantic import BaseModel

from medhodya import rules
from medhodya.knowledge import library, retrieve
from medhodya.knowledge.readings import BOOK
from medhodya.limits import Limit
from medhodya.routes.charts import Birth, explain, read

router = APIRouter(prefix="/review", tags=["review"])


class Change(BaseModel):
    action: rules.Action
    by: str
    at: str
    note: str
    exception: str
    conflicts: list[str]


class RuleRecord(BaseModel):
    id: str
    digest: str
    version: int
    status: rules.Status
    tradition: str
    shown_to_users: bool
    category: rules.Category
    condition: dict[str, Any]
    needs: list[str]
    needs_rules: list[str]
    interpretation: list[dict[str, str]]
    passages: list[dict[str, Any]]
    edition: dict[str, Any]
    quote: str | None
    support: str
    partly: bool
    exceptions: list[str]
    contradictions: list[str]
    reviewer: str | None
    approved_at: str | None
    history: list[Change]


class Desk(BaseModel):
    traditions: list[str]  # schools whose approved rules are shown
    reviewers: list[str]
    rules: list[RuleRecord]


class PageText(BaseModel):
    book: library.Book
    page: int | None
    page_url: str
    text: str


class Pages(BaseModel):
    cited: list[PageText]
    elsewhere: list[PageText]  # passages of other books on the same thing, to compare


def _record(rule: rules.Rule) -> RuleRecord:
    return RuleRecord(
        **{
            name: getattr(rule, name)
            for name in RuleRecord.model_fields
            if name not in ("shown_to_users", "history")
        },
        shown_to_users=rules.shown(rule.id),
        history=[
            Change(
                action=e.action,
                by=e.by,
                at=e.at,
                note=e.note,
                exception=e.exception,
                conflicts=list(e.conflicts),
            )
            for e in rule.history
        ],
    )


@router.get("/rules", dependencies=[Depends(Limit(30))])
def all_rules() -> Desk:
    return Desk(
        traditions=sorted(rules.traditions()),
        reviewers=sorted(rules.reviewers()),
        rules=[_record(rule) for rule in rules.rules().values()],
    )


@router.get("/pages", dependencies=[Depends(Limit(60))])
def pages_of(rule: str) -> Pages:
    """What the computer read on the pages a rule cites, and what other books say on the same words."""
    found = rules.rules().get(rule)
    if found is None:
        return Pages(cited=[], elsewhere=[])
    cited, own = [], set()
    for passage in found.passages:
        if "scan" in passage:
            book = library.books()[passage["book"]]
            own.add(book.slug)
            cited += [
                PageText(
                    book=book,
                    page=passage["page"],
                    page_url=library.page_url(book, passage["scan"]),
                    text=text,
                )
                for text in library.page_texts(book.slug, passage["scan"])
            ]
    condition = found.condition
    words = condition.get("en") or " ".join(
        (*condition.get("planets", ()), condition["kind"], str(condition.get("number") or ""))
    )
    hits = retrieve.retrieve(words, "jyotish", 12)
    return Pages(
        cited=cited,
        elsewhere=[
            PageText(book=h.book, page=h.page, page_url=h.page_url, text=h.text)
            for h in hits
            if h.book.slug not in own
        ][:3],
    )


@router.post("/try", dependencies=[Depends(Limit(30, work=0.1))])
def rules_met(birth: Birth) -> list[str]:
    """The rules that one test birth meets, to check the calculation behind them. Nothing is kept."""
    try:
        chart = calculate(read(birth))
    except InvalidBirth as problem:
        raise explain(problem) from None
    met = [f"{BOOK}.{r.rule}" for r in chart.readings.found]
    met += [f"{BOOK}.work.{s.kind}" for s in chart.career.sources] if chart.career else []
    met += [f"yoga.{y.name}" for y in chart.yogas.found] if chart.yogas else []
    known = rules.rules()
    return [rule for rule in dict.fromkeys(met) if rule in known]
