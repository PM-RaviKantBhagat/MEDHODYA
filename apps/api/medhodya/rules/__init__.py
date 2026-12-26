"""Every rule that can put words on someone's chart, and whether a Jyotishi has approved it.

A rule is a record: what must be true of the chart, what the book says, and where. The engine decides whether
the condition is met; nothing here calculates. Records come from data/readings.toml and data/rules/rules.toml.

Its review is a list of events in data/rules/reviews.jsonl, written by scripts/apply_review.py and never
changed afterwards. Each event names the exact words it speaks of by their digest, so an approval ends by
itself when the words change. No event can come from an AI: only people in reviewers.toml can decide.

    candidate -> evidence_verified -> expert_review -> approved -> active      or rejected, revoked

`evidence_verified` alone is a check and not an opinion: the rule's quote stands on the page it cites.
"""

import hashlib
import json
import tomllib
from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from functools import lru_cache
from importlib.resources import files
from typing import Any, Literal, get_args

from medhodya.config import get_settings
from medhodya.knowledge import library, readings

Status = Literal[
    "candidate", "evidence_verified", "expert_review", "approved", "active", "rejected", "revoked"
]
Action = Literal[
    "start_review", "approve", "activate", "reject", "revoke", "edit", "add_exception", "flag_conflict",
    "note",
]  # fmt: skip
Category = Literal[
    "dignity", "houses", "aspects", "yogas", "divisional_charts", "mahadasha", "antardasha",
    "transits",
    "shadbala", "ashtakavarga", "career", "marriage", "finance", "education", "family", "life_period",
    "nature",
]  # fmt: skip
CATEGORIES: tuple[Category, ...] = get_args(Category)
# What an action needs, and where it leads. None leaves the status as it is.
STEPS: dict[Action, tuple[frozenset[Status], Status | None]] = {
    "start_review": (frozenset({"candidate", "evidence_verified", "rejected", "revoked"}), "expert_review"),
    "approve": (frozenset({"expert_review"}), "approved"),
    "activate": (frozenset({"approved"}), "active"),
    "reject": (frozenset({"expert_review"}), "rejected"),
    "revoke": (frozenset({"approved", "active"}), "revoked"),
    # New words are a new version, and need a new review.
    "edit": (frozenset({"candidate", "evidence_verified", "expert_review", "rejected", "revoked"}), None),
    "add_exception": (
        frozenset({"candidate", "evidence_verified", "expert_review", "rejected", "revoked"}),
        None,
    ),
    "flag_conflict": (
        frozenset({"candidate", "evidence_verified", "expert_review", "rejected", "revoked"}),
        None,
    ),
    "note": (frozenset(get_args(Status)), None),
}
CHANGES: frozenset[Action] = frozenset({"edit", "add_exception", "flag_conflict"})
KIND: dict[str, Category] = {
    "star": "nature", "sign": "nature", "rising": "nature", "with": "nature", "house": "houses",
    "seventh": "marriage", "dasha": "mahadasha",
}  # fmt: skip
# Verse 20.11 says how much of a house's effects comes, so no house may be read without it.
HOUSE_NEEDS = ("brihat-jataka.shares", "surya-siddhanta.hidden")


class BadReview(ValueError):
    """An event that breaks the rules above. The message is for the person applying the review."""


@dataclass(frozen=True, slots=True)
class Reviewer:
    id: str
    name: str
    credentials: str
    public: bool = False  # whether this person agreed to be named on the site


@dataclass(frozen=True, slots=True)
class Event:
    rule: str
    digest: str  # of the words before this event
    action: Action
    by: str
    at: str  # ISO 8601, UTC
    note: str = ""
    points: tuple[dict[str, str], ...] = ()  # edit: the new interpretation
    exception: str = ""  # add_exception
    conflicts: tuple[str, ...] = ()  # flag_conflict: ids of rules that say otherwise


@dataclass(frozen=True, slots=True)
class Rule:
    id: str
    tradition: str
    category: Category
    condition: dict[str, Any]
    needs: tuple[str, ...]  # what the calculation must have, such as a birth time
    needs_rules: tuple[str, ...]  # rules that must be active as well
    interpretation: tuple[dict[str, str], ...]  # area, mark, en, hi
    passages: tuple[dict[str, Any], ...]
    edition: dict[str, Any]
    quote: str | None
    support: str  # page_image or computer_text: what the wording was checked against
    partly: bool  # the verse also has things we do not repeat
    exceptions: tuple[str, ...] = ()
    contradictions: tuple[str, ...] = ()
    version: int = 1
    status: Status = "candidate"
    reviewer: str | None = None
    approved_at: str | None = None
    history: tuple[Event, ...] = field(default=(), compare=False)

    @property
    def digest(self) -> str:
        """Of everything a reviewer approves. Their status and notes are not part of it."""
        words = [
            self.id, self.tradition, self.category, self.condition, self.needs, self.needs_rules,
            self.interpretation, self.passages, self.edition, self.quote, self.support, self.partly,
            self.exceptions, self.contradictions,
        ]  # fmt: skip
        return hashlib.sha256(
            json.dumps(words, sort_keys=True, ensure_ascii=False, default=list).encode()
        ).hexdigest()


def _data(name: str) -> str:
    return (files("medhodya") / "data/rules" / name).read_text(encoding="utf-8")


@lru_cache
def reviewers() -> dict[str, Reviewer]:
    return {r["id"]: Reviewer(**r) for r in tomllib.loads(_data("reviewers.toml")).get("reviewer", [])}


@lru_cache
def traditions() -> frozenset[str]:
    """Schools whose approved rules may be shown. Each school's rules stay in a space of their own."""
    return frozenset(tomllib.loads(_data("reviewers.toml"))["traditions"])


def events() -> tuple[Event, ...]:
    return tuple(read_event(json.loads(line)) for line in _data("reviews.jsonl").splitlines() if line.strip())


def read_event(raw: dict[str, Any]) -> Event:
    try:
        event = Event(
            **{
                **raw,
                "points": tuple(raw.get("points", ())),
                "conflicts": tuple(raw.get("conflicts", ())),
            }
        )
    except TypeError as problem:
        raise BadReview(f"not a review event: {problem}") from None
    if event.action not in STEPS:
        raise BadReview(f"unknown action {event.action!r}")
    return event


def _from_readings() -> Iterable[Rule]:
    for r in readings.candidates():
        house = r["category"] == "house"
        yield Rule(
            id=r["id"],
            tradition=r["tradition"],
            category=KIND[r["category"]],
            condition=r["condition"],
            needs=tuple(r["needs"]),
            needs_rules=HOUSE_NEEDS if house else (),
            interpretation=tuple(r["interpretation"]),
            passages=tuple(r["passages"]),
            edition=r["edition"],
            quote=r["quote"],
            support=r["textual_support"],
            partly=r["verse_says_more"],
            contradictions=(r["contradictions"]["en"],) if r["contradictions"] else (),
        )


def _from_file() -> Iterable[Rule]:
    for r in tomllib.loads(_data("rules.toml"))["rule"]:
        yield Rule(
            id=r["id"],
            tradition=r["tradition"],
            category=r["category"],
            condition=r["condition"],
            needs=("birth_time",),
            needs_rules=(),
            interpretation=tuple(r["interpretation"]),
            passages=tuple(r["passages"]),
            edition={"title": r["edition"]},
            quote=None,
            support=r["support"],
            partly=False,
            exceptions=tuple(r.get("exceptions", ())),
        )


def _quoted(rule: Rule) -> bool:
    if not rule.quote:
        return False
    first = rule.passages[0]
    return any(rule.quote in text for text in library.page_texts(first["book"], first["scan"]))


@lru_cache
def candidates() -> dict[str, Rule]:
    """The records as written, before any review."""
    found: dict[str, Rule] = {}
    for rule in (*_from_readings(), *_from_file()):
        if rule.id in found:
            raise ValueError(f"two rules are called {rule.id}")
        found[rule.id] = replace(rule, status="evidence_verified") if _quoted(rule) else rule
    return found


def apply(rule: Rule, event: Event, people: dict[str, Reviewer]) -> Rule:
    """The rule after one event. Raises BadReview when the event may not happen."""
    if event.by not in people:
        raise BadReview(f"{rule.id}: {event.by!r} is not in reviewers.toml")
    if event.digest != rule.digest:
        raise BadReview(f"{rule.id}: the words have changed since they were reviewed")
    allowed, leads_to = STEPS[event.action]
    if rule.status not in allowed:
        raise BadReview(f"{rule.id}: cannot {event.action} while it is {rule.status}")
    if event.action in ("reject", "revoke", "note") and not event.note.strip():
        raise BadReview(f"{rule.id}: {event.action} needs a note that says why")
    after = replace(rule, history=(*rule.history, event))
    if event.action == "edit":
        kept = {"area", "mark", "en", "hi"}
        if not event.points or any(set(p) != kept or not all(p.values()) for p in event.points):
            raise BadReview(f"{rule.id}: each new line needs an area, a mark, English and Hindi")
        after = replace(after, interpretation=event.points)
    elif event.action == "add_exception":
        if not event.exception.strip():
            raise BadReview(f"{rule.id}: the exception is empty")
        after = replace(after, exceptions=(*rule.exceptions, event.exception))
    elif event.action == "flag_conflict":
        unknown = [c for c in event.conflicts if c not in candidates() or c == rule.id]
        if not event.conflicts or unknown:
            raise BadReview(f"{rule.id}: not another rule: {', '.join(unknown) or 'none given'}")
        after = replace(after, contradictions=(*rule.contradictions, *event.conflicts))
    if event.action in CHANGES:
        base = candidates()[rule.id].status
        return replace(after, version=rule.version + 1, status=base, reviewer=None, approved_at=None)
    if leads_to is None:
        return after
    decided = leads_to in ("approved", "active", "rejected", "revoked")
    return replace(
        after,
        status=leads_to,
        reviewer=event.by if decided else None,
        approved_at=event.at if leads_to == "approved" else after.approved_at if decided else None,
    )


def replay(log: Iterable[Event], people: dict[str, Reviewer], strict: bool = True) -> dict[str, Rule]:
    """Every rule with its review. Not strict: a rule whose log no longer holds goes back to the start."""
    now, broken = dict(candidates()), set[str]()
    for event in log:
        if event.rule in broken:
            continue
        try:
            if event.rule not in now:
                raise BadReview(f"no rule is called {event.rule}")
            now[event.rule] = apply(now[event.rule], event, people)
        except BadReview:
            if strict:
                raise
            broken.add(event.rule)
            if event.rule in now:
                now[event.rule] = candidates()[event.rule]
    return now


@lru_cache
def rules() -> dict[str, Rule]:
    return replay(events(), reviewers(), strict=False)


def shown(rule_id: str) -> bool:
    """Whether what this rule says may reach a user. The one gate for every personal reading."""
    if get_settings().show_candidate_readings:
        return True
    rule = rules().get(rule_id)
    return (
        rule is not None
        and rule.status == "active"
        and rule.tradition in traditions()
        and all(shown(other) for other in rule.needs_rules)
    )
