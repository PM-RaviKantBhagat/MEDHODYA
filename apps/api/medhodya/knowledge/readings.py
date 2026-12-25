"""The words for the engine's readings, from data/readings.toml, in one language. No AI is used."""

import tomllib
from dataclasses import dataclass
from functools import lru_cache
from importlib.resources import files
from typing import Any, Literal, cast

from medhodya.knowledge import library
from medhodya.knowledge.library import Book

Mark = Literal["good", "hard", "plain"]
Area = Literal[
    "nature", "work", "money", "learning", "name", "family", "marriage", "friends", "comfort", "travel"
]
BOOK = "brihat-jataka"
MARKS: dict[str, Mark] = {"+": "good", "-": "hard", "=": "plain"}
# Verses that give a planet the effects written for another one in the same house.
SAME_AS = {"mars": (219, "20.6"), "mercury": (219, "20.6"), "venus": (220, "20.8"), "saturn": (220, "20.9")}


@dataclass(frozen=True, slots=True)
class Point:
    area: Area
    mark: Mark
    text: dict[str, str]


@dataclass(frozen=True, slots=True)
class Cited:
    verse: str
    page: int | None
    page_url: str


@dataclass(frozen=True, slots=True)
class Entry:
    points: tuple[Point, ...]
    cited: tuple[Cited, ...]
    quote: str | None
    note: dict[str, str] | None
    partly: bool  # the verse also says things we do not repeat
    scans: tuple[int, ...]


def book() -> Book:
    return library.books()[BOOK]


def _cite(scan: int, verse: str) -> Cited:
    return Cited(verse, library.printed_page(book(), scan), library.page_url(book(), scan))


def _point(line: str) -> Point:
    head, en, hi = (part.strip() for part in line.split("|"))
    mark, area = head.split()
    return Point(cast(Area, area), MARKS[mark], {"en": en, "hi": hi})


@lru_cache
def entries() -> dict[str, Entry]:
    found = {}
    source = files("medhodya") / "data/readings.toml"
    for raw in tomllib.loads(source.read_text(encoding="utf-8"))["reading"]:
        first = raw["for"][0].split(".")[0]
        for rule in raw["for"]:
            planet, kind = rule.split(".")[:2]
            cited = [_cite(*raw["at"])]
            if kind == "house" and (planet != first or rule == "saturn.house.2"):
                cited.append(_cite(*SAME_AS[planet]))
            found[rule] = Entry(
                points=tuple(_point(line) for line in raw["points"].splitlines() if line),
                cited=tuple(cited),
                quote=raw.get("quote"),
                note={"en": raw["note_en"], "hi": raw["note_hi"]} if "note_en" in raw else None,
                partly=raw.get("partly", False),
                scans=(raw["at"][0], *([SAME_AS[planet][0]] if len(cited) > 1 else [])),
            )
    return found


def place(rule: str) -> tuple[str, int | None]:
    """The kind of place a rule speaks of, and the number of its Nakshatra, sign or house."""
    parts = rule.split(".")
    if parts[0] == "rising":
        return "rising", int(parts[1])
    if parts[0] == "seventh":
        return "seventh", 7
    if parts[1] in ("star", "sign", "house") and parts[2].isdigit():
        return parts[1], int(parts[2])
    return parts[1], None


def candidates() -> list[dict[str, Any]]:
    """Every rule as a record for the review. All are candidates: none may reach a user before approval.

    The engine decides whether `condition` is met, and names the rule by its id (`Chart.readings.found`).
    Empty fields are ones nobody has filled. They must not be guessed.
    """
    source, records = book(), []
    for rule, entry in entries().items():
        kind, number = place(rule)
        first = rule.split(".")[0]
        planets = [first] if first not in ("rising", "seventh") else []
        if kind == "with":
            planets.append(rule.split(".")[2])
        needs = ["birth_time"] if kind in ("rising", "house", "seventh", "dasha") else []
        records.append(
            {
                "id": f"{BOOK}.{rule}",
                "tradition": "varahamihira",  # the book's own author, not Parashara
                "category": kind,
                "condition": {"rule": rule, "kind": kind, "planets": planets, "number": number},
                "needs": needs,
                "interpretation": [{"area": p.area, "mark": p.mark, **p.text} for p in entry.points],
                "passages": [
                    {"book": BOOK, "scan": scan, "page": c.page, "verse": c.verse, "url": c.page_url}
                    for scan, c in zip(entry.scans, entry.cited, strict=True)
                ],
                "edition": {"title": source.title, "translator": source.translator, "year": source.year},
                "quote": entry.quote,
                # The image of the page with 14.5 is blurred, so its words rest on the computer's reading.
                "textual_support": "computer_text" if entry.cited[0].verse == "14.5" else "page_image",
                "verse_says_more": entry.partly,
                "known_exceptions": None,
                "contradictions": entry.note,
                "status": "candidate",
                "reviewer": None,
                "reviewer_notes": None,
                "approved_at": None,
            }
        )
    return records
