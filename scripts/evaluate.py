"""Measures the parts of MEDHODYA that can be measured, and says which cannot be yet.

    uv run python scripts/evaluate.py                        what needs no case records
    uv run python scripts/evaluate.py --cases FILE           adds case records, without the holdout
    uv run python scripts/evaluate.py --cases FILE --holdout the holdout alone: once, for a finished version

Case records are about real people. They stay out of this public repository, and only totals are printed.
Their form, and what these numbers do and do not show: docs/EVALUATION.md. None of this measures whether
Jyotish predicts events.
"""

import argparse
import hashlib
import json
import sys
import tomllib
from collections import Counter, defaultdict
from collections.abc import Callable
from importlib.resources import files
from pathlib import Path
from typing import Any

from medhodya import rules
from medhodya.knowledge import companion, library, retrieve
from medhodya.predict.report import build
from medhodya.predict.topics import TOPICS
from medhodya_engine import BirthInput, calculate

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "tests/api"))
from companion_questions import EXPECTED  # noqa: E402

FIRST = 8
HOLDOUT = 5  # one case in five, chosen by its id and never by hand
Found = list[tuple[str, int]]


def questions() -> list[tuple[str, set[tuple[str, int]], library.Shelf]]:
    """Test questions whose saved answer names a page. That page, or the next to it, is the right result."""
    raw = tomllib.loads((files("medhodya") / "data/answers.toml").read_text("utf-8"))["answer"]
    pages = {a["id"]: {(q[0], q[1]) for q in a["quotes"]} for a in raw if a.get("quotes")}
    return [
        (question, pages[name], library.books()[next(iter(pages[name]))[0]].shelf)
        for name, asked in EXPECTED.items()
        if name in pages
        for question in asked
    ]


def retrieval(find: Callable[[str, library.Shelf], Found]) -> tuple[float, float]:
    """How often a right page is among the first results, and the mean of 1 / its place."""
    hits = places = 0.0
    asked = questions()
    for question, right, shelf in asked:
        good = [
            any(b == book and abs(s - scan) <= 1 for book, scan in right) for b, s in find(question, shelf)
        ]
        hits += any(good)
        places += next((1 / n for n, g in enumerate(good, 1) if g), 0)
    return hits / len(asked), places / len(asked)


def _by_search(question: str, shelf: library.Shelf) -> Found:
    found = library.search(question, shelf, size=FIRST).passages
    return [(p.book.slug, int(p.page_url.rsplit("/n", 1)[1]) + 1) for p in found]


def _by_both(question: str, shelf: library.Shelf) -> Found:
    return [(h.book.slug, h.scan) for h in retrieve.retrieve(question, shelf, FIRST)]


def birth_of(case: dict[str, Any]) -> BirthInput:
    from medhodya.routes.charts import Birth, read

    return read(Birth(**case["birth"]))


def references() -> list[BirthInput]:
    from datetime import datetime

    charts = json.loads((ROOT / "tests/golden/reference_charts.json").read_text("utf-8"))["charts"]
    births = []
    for c in charts[:40]:
        at = datetime.fromisoformat(c["utc"]).replace(tzinfo=None)
        births.append(
            BirthInput(
                birth_date=at.date(),
                local_time=at.time(),
                accuracy="exact",
                latitude=c["latitude"],
                longitude=c["longitude"],
                timezone="UTC",
            )  # fmt: skip
        )
    return births


def system() -> None:
    births = references()
    again = sum(
        calculate(b).input_hash == calculate(b).input_hash and calculate(b).planets == calculate(b).planets
        for b in births
    )
    line("Calculation consistency", again, len(births), "the same birth gives the same chart")

    for name, find in (("word search", _by_search), ("word and meaning", _by_both)):
        first, place = retrieval(find)
        print(
            f"Retrieval, {name}: right page in the first {FIRST} for {first:.1%} of {len(questions())} "
            f"questions, MRR {place:.3f}"
        )

    known = rules.rules().values()
    quoted = [r for r in known if r.quote]
    line(
        "Citation accuracy, rules",
        sum(rules._quoted(r) for r in quoted),
        len(quoted),
        "quote stands on its page",
    )
    said = [q for a in companion.answers().values() for q in a.quotes if q.text and q.page_url]
    good = 0
    for q in said:
        page = library.page_texts(q.book.slug, int(q.page_url.rsplit("/n", 1)[1]) + 1)
        good += any(q.text in " ".join(text.split()) for text in page)
    line("Citation accuracy, answers", good, len(said), "quote stands on its page")

    statements = unsupported = conflicts = 0
    for birth in births[:10]:
        for topic in TOPICS:
            report = build(birth, topic, "en")
            statements += len(report.interpretation)
            unsupported += sum(not rules.shown(s.rule) for s in report.interpretation)
            conflicts += bool(report.supporting) and bool(report.conflicting)
    print(f"Statements about a person: {statements}, of which without an approved rule: {unsupported}")
    print(
        f"Reports that show both sides: {conflicts}"
        if statements
        else "Contradiction handling: not measured, no rule is approved"
    )
    print(
        "Rules by status:", ", ".join(f"{n} {s}" for s, n in Counter(r.status for r in known).most_common())
    )


def held_out(case: dict[str, Any]) -> bool:
    return int(hashlib.sha256(case["id"].encode()).hexdigest(), 16) % HOLDOUT == 0


def cases(path: Path, holdout: bool) -> None:
    every = [json.loads(row) for row in path.read_text("utf-8").splitlines() if row.strip()]
    chosen = [c for c in every if held_out(c) == holdout]
    print(
        f"\nCase records: {len(chosen)} of {len(every)} ({'holdout' if holdout else 'without the holdout'})"
    )
    applied: dict[str, list[bool]] = defaultdict(list)
    agreed: list[bool] = []
    for case in chosen:
        met = {r.id for r in build(birth_of(case), "chart", "en").rules}
        labels: dict[str, dict[str, bool]] = case.get("labels", {})  # reviewer -> rule -> applies
        for given in labels.values():
            applied[case["birth"]["accuracy"]] += [(rule in met) == holds for rule, holds in given.items()]
        for rule in {r for given in labels.values() for r in given}:
            votes = [given[rule] for given in labels.values() if rule in given]
            if len(votes) > 1:
                agreed.append(len(set(votes)) == 1)
    for accuracy, right in sorted(applied.items()):
        line(f"Rule application, birth time {accuracy}", sum(right), len(right), "as the reviewer marked it")
    if not applied:
        print("Rule application: not measured, no reviewer has marked a case")
    if agreed:
        line("Reviewer agreement", sum(agreed), len(agreed), "all reviewers marked it the same")
    else:
        print("Reviewer agreement: not measured, it needs two reviewers on one case")


def line(name: str, good: int, of: int, what: str) -> None:
    print(f"{name}: {good} of {of} ({good / of:.1%}), {what}" if of else f"{name}: not measured")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--cases", type=Path)
    parser.add_argument("--holdout", action="store_true")
    options = parser.parse_args()
    system()
    if options.cases:
        cases(options.cases, options.holdout)
    else:
        print("Rule application and reviewer agreement: not measured, there are no case records")
