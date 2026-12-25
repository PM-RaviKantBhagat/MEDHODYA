"""Finds the passages that bear on a question: by word, by meaning, then ranked together.

By word is the Library's own search. By meaning uses the vectors made by scripts/build_vectors.py, which know
that words keep the same company in our books. Neither leaves the server, and no AI service is used.
"""

import hashlib
import re
from collections.abc import Sequence
from dataclasses import dataclass
from functools import lru_cache
from importlib.resources import files

import numpy as np
from numpy.typing import NDArray

from medhodya.knowledge import library
from medhodya.knowledge.words import Idea, read

POOL = 60  # from each search, before they are ranked together
SPREAD = 20  # a place near the top counts for more; a larger number evens it out
# Measured with scripts/evaluate.py: ranking by rare words helps, and meaning weighed any higher finds fewer
# of the right pages. It is kept for questions whose own words are not in the books.
MEANING = 0.15
UNKNOWN = 8.0  # the rarity of a word that is in almost no passage
NEAREST = 0.35  # a passage found by meaning alone must be at least this close


@dataclass(frozen=True, slots=True)
class Hit:
    id: int  # the passage in its shelf's file, so that an answer can name it
    shelf: library.Shelf
    book: library.Book
    page: int | None
    scan: int
    page_url: str
    text: str
    coverage: float  # the share of the question's ideas in the passage, rare ones counting for more


@dataclass(frozen=True, slots=True)
class _Vectors:
    column: dict[str, int]
    rarity: NDArray[np.float32]
    words: NDArray[np.float32]
    ids: NDArray[np.int32]
    passages: NDArray[np.float32]


@lru_cache
def _vectors(shelf: library.Shelf) -> _Vectors:
    folder = files("medhodya") / "data/library"
    with (folder / f"{shelf}.npz").open("rb") as file, np.load(file, allow_pickle=False) as stored:
        if str(stored["library"]) != hashlib.sha256((folder / f"{shelf}.sqlite").read_bytes()).hexdigest():
            raise RuntimeError(f"{shelf}.npz is older than its library: run scripts/build_vectors.py")
        passages = stored["passages"].astype(np.float32)
        passages /= np.maximum(np.linalg.norm(passages, axis=1, keepdims=True), 1e-9)
        return _Vectors(
            {str(term): i for i, term in enumerate(stored["terms"])},
            stored["rarity"],
            stored["words"].astype(np.float32),
            stored["ids"],
            passages,
        )


@lru_cache
def vocabulary() -> frozenset[str]:
    """Every word that stands in several passages of our books."""
    return frozenset(term for shelf in library.SHELVES for term in _vectors(shelf).column)


def _rarity(ideas: Sequence[Idea], shelf: library.Shelf) -> dict[str, float]:
    known = _vectors(shelf)
    return {
        idea.key: float(known.rarity[known.column[idea.key]]) if idea.key in known.column else UNKNOWN
        for idea in ideas
    }


def _by_meaning(ideas: Sequence[Idea], shelf: library.Shelf) -> list[int]:
    known = _vectors(shelf)
    columns = [known.column[idea.key] for idea in ideas if idea.key in known.column]
    if not columns:
        return []
    question = known.words[columns].sum(axis=0)
    closeness = known.passages @ (question / max(float(np.linalg.norm(question)), 1e-9))
    best = np.argsort(-closeness, kind="stable")[:POOL]
    return [int(known.ids[i]) for i in best if closeness[i] >= NEAREST]


def _by_word(ideas: Sequence[Idea], shelf: library.Shelf) -> list[int]:
    return library.ids(ideas, shelf, POOL)


def as_passage(hit: Hit, question: str) -> library.Passage:
    """For showing, with the words of the question marked."""
    wanted = {idea.key for idea in read(question)}
    parts: list[library.Part] = []
    for piece in re.split(r"(\w+)", hit.text):
        found = any(idea.key in wanted for idea in read(piece))
        if parts and parts[-1].found == found:
            parts[-1] = library.Part(parts[-1].text + piece, found)
        elif piece:
            parts.append(library.Part(piece, found))
    return library.Passage(hit.book, hit.page, hit.page_url, parts)


def retrieve(question: str, shelf: library.Shelf, size: int = 6) -> list[Hit]:
    """The best passages first. Empty when the books have nothing on it."""
    ideas = [idea for idea in read(question) if idea.key != "=name"]
    if not ideas:
        return []
    score: dict[int, float] = {}
    for weight, found in ((1.0, _by_word(ideas, shelf)), (MEANING, _by_meaning(ideas, shelf))):
        for place, number in enumerate(found):
            score[number] = score.get(number, 0) + weight / (SPREAD + place)
    wanted = _rarity(ideas, shelf)
    ranked = []
    for number in score:
        slug, page, scan, text = library.passage(number, shelf)
        book = library.books()[slug]
        there = {idea.key for idea in read(text)}
        coverage = sum(w for idea, w in wanted.items() if idea in there) / sum(wanted.values())
        hit = Hit(number, shelf, book, page, scan, library.page_url(book, scan), text, coverage)
        ranked.append((score[number] * (0.5 + coverage), hit))
    ranked.sort(key=lambda pair: (-pair[0], pair[1].id))
    return [hit for _, hit in ranked[:size]]
