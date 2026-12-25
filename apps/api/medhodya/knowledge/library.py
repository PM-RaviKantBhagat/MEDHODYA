"""Search in our own books. Nothing leaves the server, and no AI is used.

The files are made by scripts/build_library.py from old prints. A computer read the pages, and no Jyotishi has
reviewed them, so every passage is shown with its page and a link to the scan.
"""

import sqlite3
import threading
from collections.abc import Sequence
from dataclasses import dataclass
from functools import lru_cache
from importlib.resources import files
from typing import Literal, get_args

from medhodya.knowledge.words import Idea, read

Shelf = Literal["jyotish", "vedas"]
SHELVES: tuple[Shelf, ...] = get_args(Shelf)
PAGE = 10  # passages on a page
MOST = 100  # the best matches are ranked and can be read, 10 at a time
START, END = "\x02", "\x03"  # around each word found
_open = threading.local()


@dataclass(frozen=True, slots=True)
class Book:
    slug: str
    shelf: Shelf
    title: str
    author: str
    translator: str | None
    year: int
    url: str


@dataclass(frozen=True, slots=True)
class Part:
    text: str
    found: bool


@dataclass(frozen=True, slots=True)
class Passage:
    book: Book
    page: int | None  # as printed. None when the number could not be read
    page_url: str
    parts: list[Part]


@dataclass(frozen=True, slots=True)
class Found:
    passages: list[Passage]
    total: int  # up to MOST
    all_words: bool  # False when the passages have only some of the words asked for


def _db(shelf: Shelf) -> sqlite3.Connection:
    """One connection for each thread. The files are never written to."""
    connections: dict[str, sqlite3.Connection] = _open.__dict__.setdefault("connections", {})
    if shelf not in connections:
        path = files("medhodya") / f"data/library/{shelf}.sqlite"
        connections[shelf] = sqlite3.connect(f"file:{path}?mode=ro&immutable=1", uri=True)
    return connections[shelf]


@lru_cache
def books() -> dict[str, Book]:
    return {
        row[0]: Book(row[0], shelf, *row[1:])
        for shelf in SHELVES
        for row in _db(shelf).execute(
            "select slug, title, author, translator, year, url from source order by id"
        )
    }


def page_url(book: Book, scan: int) -> str:
    return f"{book.url}/page/n{scan - 1}"  # Archive.org counts the pages of a scan from 0


def printed_page(book: Book, scan: int) -> int | None:
    row = (
        _db(book.shelf)
        .execute(
            "select page from passage where scan = ? and source_id = (select id from source where slug = ?)",
            (scan, book.slug),
        )
        .fetchone()
    )
    return row[0] if row else None


def page_texts(slug: str, scan: int) -> list[str]:
    """What the computer read on one page."""
    rows = _db(books()[slug].shelf).execute(
        "select text from passage where scan = ? and source_id = (select id from source where slug = ?)",
        (scan, slug),
    )
    return [" ".join(row[0].split()) for row in rows]


def _match(ideas: Sequence[Idea], joiner: str) -> str:
    return joiner.join("(" + " OR ".join(f'"{s}"' for s in idea.spellings) + ")" for idea in ideas)


def _parts(marked: str) -> list[Part]:
    parts = []
    for n, piece in enumerate(marked.split(START)):
        found, _, rest = piece.rpartition(END) if n else ("", "", piece)
        parts += [Part(found, True)] if found else []
        parts += [Part(rest, False)] if rest else []
    return parts


def _nearness(parts: list[Part], wanted: int) -> float:
    """1 when the ideas stand side by side, near 0 when far apart. FTS5 ranks by word counts alone."""
    at, last, best = 0, {}, 0.0
    for part in parts:
        words = part.text.split()
        for idea in read(part.text) if part.found else ():
            last[idea.key] = at
            if len(last) >= wanted:
                best = max(best, wanted / (at - min(last.values()) + wanted))
        at += len(words)
    return best


def ids(ideas: Sequence[Idea], shelf: Shelf, most: int) -> list[int]:
    """The passages with any of the ideas, the best first."""
    match = _match([idea for idea in ideas if idea.spellings], " OR ")
    if not match:
        return []
    rows = _db(shelf).execute(
        "select rowid from words where words match ? order by bm25(words), rowid limit ?", (match, most)
    )
    return [row[0] for row in rows]


def passage(number: int, shelf: Shelf) -> tuple[str, int | None, int, str]:
    """Its book, printed page, scan and text."""
    row: tuple[str, int | None, int, str] = (
        _db(shelf)
        .execute(
            """select source.slug, passage.page, passage.scan, passage.text
               from passage join source on source.id = passage.source_id where passage.id = ?""",
            (number,),
        )
        .fetchone()
    )
    return row


def search(query: str, shelf: Shelf, page: int = 1, size: int = PAGE) -> Found:
    wanted = [idea for idea in read(query) if idea.key != "=name"]  # "names of the signs": look for the signs
    ideas = [idea for idea in wanted if idea.spellings]
    if not ideas:
        return Found([], 0, False)
    db = _db(shelf)
    for all_words in (True, False):
        match = _match(ideas, " AND " if all_words else " OR ")
        total = db.execute("select count(*) from words where words match ?", (match,)).fetchone()[0]
        if total or len(ideas) == 1:
            break
    rows = db.execute(
        """select source.slug, passage.page, passage.scan, highlight(words, 0, ?, ?), bm25(words) as score
           from words join passage on passage.id = words.rowid join source on source.id = passage.source_id
           where words match ? order by score, passage.id limit ?""",
        (START, END, match, MOST),
    )
    ranked = []
    for slug, number, scan, marked, score in rows:
        parts, book = _parts(marked), books()[slug]
        near = _nearness(parts, len(ideas)) if all_words and len(ideas) > 1 else 0
        ranked.append((score * (1 + 2 * near), Passage(book, number, page_url(book, scan), parts)))
    ranked.sort(key=lambda r: r[0])  # bm25 is negative: lower is better
    return Found(
        [p for _, p in ranked[(page - 1) * size : page * size]],
        min(total, MOST),
        total > 0 and all_words and len(ideas) == len(wanted),
    )
