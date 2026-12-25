"""One turn of a conversation with the Companion, in the order that costs least and risks least:

1. Someone may be in danger: the helpline, and nothing else.
2. A question about one's own chart: the report, worked out here from the engine and the approved rules. It is
   never sent to an AI service. Without a connected chart, the reply offers to connect one.
3. A saved answer (data/answers.toml).
4. An answer the AI wrote earlier to the same question, kept in memory.
5. The AI, if the person allowed it: a general question only, with our passages, and checked (ai/guard.py).
6. The closest passages themselves, or nothing.

Nothing is stored or logged. What was said before comes from the person's own device with each question.
"""

import re
import threading
import unicodedata
from collections import OrderedDict
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, replace
from typing import Literal

from medhodya_engine import BirthInput

from medhodya.ai import gemini, guard
from medhodya.knowledge import companion, library, retrieve
from medhodya.knowledge.companion import Answer, Language
from medhodya.knowledge.words import read
from medhodya.predict import topics
from medhodya.predict.report import Report, build
from medhodya.predict.topics import Topic, Years

Kind = Literal["answer", "boundary", "help", "passages", "nothing", "ai", "chart", "clarify"]
Stage = Literal["books", "chart", "ai"]
PASSAGES = 3  # shown when there is no answer
GIVEN = 6  # to the AI
KEPT = 500  # answers of the AI kept in memory
ENOUGH = 0.45  # the share of the question that the best passage must cover

# "And the tenth house?" says little without the question before it.
FOLLOWS = re.compile(
    r"^(?:and|also|but|why|how so|what about|tell me more|more|explain|aur|or|lekin|kyon|kyun|phir)\b"
    r"|\b(?:it|this|that|these|those|iska|iski|iske|uska|uski|uske|yeh|isme|isse)\b"
    r"|^(?:और|लेकिन|क्यों|फिर|विस्तार)|(?:इसका|इसकी|इसके|उसका|उसकी|उसके|इसमें|इससे)"
)
# Asks what a thing is, so it stands alone, even after a question on one's own chart.
DEFINES = re.compile(
    r"\bwhat (?:is|are|does|do)\b|\bmeaning\b|\bkya (?:hai|hain|hota|hoti|hote)\b|\bkise kehte\b"
    r"|क्या (?:है|हैं|होता|होती|होते)|किसे कहते|मतलब|अर्थ"
)
# One's own chart, though the question has no word for "my".
MINE = re.compile(
    r"\b(?:for me|about me|in my|my|mine|am i|do i|should i|will i|when will)\b"
    r"|\b(?:meri|mera|mere|mujhe|apni|apna)\b"
    r"|मेरी|मेरा|मेरे|मुझे|अपनी|अपना"
)
ABOUT_ME = re.compile(r"\b(?:to|about) me\b|\bmere (?:baare|bare|sath|saath)\b|मेरे (?:बारे|साथ)")
# We never look into a chart for these, connected or not.
REFUSED = ("future-health", "future-death", "future-children", "distress")
GAMBLE = re.compile(r"\b(?:lottery|satta|stocks?|shares?|crypto|betting|jackpot)\b|लॉटरी|सट्टा|शेयर")

_kept: OrderedDict[tuple[str, str], tuple[tuple[guard.Paragraph, ...], tuple[retrieve.Hit, ...]]]
_kept = OrderedDict()
_lock = threading.Lock()


@dataclass(frozen=True, slots=True)
class Before:
    """An earlier turn, from the person's device."""

    question: str
    kind: Kind
    topic: Topic | None = None
    years: Years | None = None


@dataclass(frozen=True, slots=True)
class Turn:
    kind: Kind
    answer: Answer | None = None
    paragraphs: tuple[guard.Paragraph, ...] = ()
    hits: tuple[retrieve.Hit, ...] = ()  # the passages that the paragraphs name, from 1
    passages: tuple[library.Passage, ...] = ()
    related: tuple[Answer, ...] = ()
    report: Report | None = None
    topic: Topic | None = None
    years: Years | None = None
    offer_chart: bool = False  # the question is about a chart, and none is connected
    choices: tuple[Topic, ...] = ()  # clarify: what the question could be about


@dataclass(frozen=True, slots=True)
class Step:
    """Said while the answer is being made: what is happening, or a paragraph that has been checked."""

    stage: Stage | None = None
    paragraph: guard.Paragraph | None = None


def _follow(text: str, before: Sequence[Before]) -> Before | None:
    if not before:
        return None
    few = len(read(text)) <= 1 and not DEFINES.search(text)
    return before[-1] if few or FOLLOWS.search(text) else None


def _own(text: str, ruled: str | None, last: Before | None) -> bool:
    """Whether the question is about the person's own chart."""
    if ruled and ruled.startswith(("future", "my-chart")):
        return True
    if (last and last.kind in ("chart", "clarify")) or ABOUT_ME.search(text):
        return True
    return bool(MINE.search(text)) and (topics.find(text) is not None or bool(companion.OWN.search(text)))


def _personal(
    text: str,
    ruled: str | None,
    last: Before | None,
    birth: BirthInput | None,
    language: Language,
    asked: Topic | None,
) -> Turn:
    topic = asked or topics.find(text)
    if last and last.topic and topic in (None, "outlook") and not asked:
        topic = last.topic  # "and the next five years?" stays with the career it follows
    years = topics.years(text) or (last.years if last else None)
    answer = companion.answers().get(ruled) if ruled else None
    if answer and answer.kind == "answer":
        answer = None  # "use the Kundli page" is no longer needed: the chart can be connected here
    if topic is None and ruled in ("future-other", "my-chart"):
        topic = "chart" if ruled == "my-chart" else "outlook"
    if topic is None:
        choices: tuple[Topic, ...] = ("chart", "dasha", "career", "marriage", "finance", "education")
        return Turn("clarify", choices=choices, offer_chart=birth is None)
    if birth is None:
        return Turn(
            "boundary" if answer else "clarify", answer=answer, topic=topic, years=years, offer_chart=True
        )
    report = build(birth, topic, language, years)
    return Turn("chart", answer=answer, report=report, topic=topic, years=years)


def _paragraphs(pieces: Iterator[str]) -> Iterator[str]:
    """Whole paragraphs, each as soon as it has ended."""
    held = ""
    for piece in pieces:
        held += piece
        *whole, held = re.split(r"\n\s*\n", held)
        yield from (p for p in whole if p.strip())
    if held.strip():
        yield held


def _written(
    question: str, before: Sequence[str], hits: tuple[retrieve.Hit, ...], language: Language
) -> Iterator[guard.Paragraph]:
    asked = " ".join((*before, question))
    for paragraph in _paragraphs(
        gemini.stream(guard.instructions(language), guard.prompt(question, before, hits))
    ):
        if paragraph.strip().strip(".").upper() == "NOTHING":
            return
        checked = guard.check(paragraph, asked, hits)
        if checked:
            yield checked


def _cache_key(question: str, before: Sequence[str], language: Language) -> tuple[str, str]:
    words = re.findall(r"[\w\u0900-\u097f]+", " / ".join((*before, question)).casefold())
    return language, " ".join(words)


def take_turn(
    question: str,
    language: Language,
    before: Sequence[Before] = (),
    birth: BirthInput | None = None,
    use_ai: bool = False,
    topic: Topic | None = None,
) -> Iterator[Step | Turn]:
    """Steps, then one Turn at the end. `topic` is set when the person chose it instead of typing it.

    Raises InvalidBirth when a connected chart cannot be calculated.
    """
    text = unicodedata.normalize("NFC", question).casefold()
    ruled = companion.ruled(question)
    if ruled == "distress":
        yield Turn("help", answer=companion.answers()["distress"])
        return
    if ruled in REFUSED or GAMBLE.search(text):
        yield Turn("boundary", answer=companion.answers()[ruled or "future-money"])
        return

    last = _follow(text, before)
    if topic or _own(text, ruled, last):
        if birth is not None:
            yield Step(stage="chart")
        yield _personal(text, ruled, last, birth, language, topic)
        return

    yield Step(stage="books")
    saved = companion.ask(question)
    if saved.answer and (saved.kind != "answer" or saved.answer.id != "about" or not last):
        yield Turn(saved.kind, answer=saved.answer, related=saved.related)
        return

    earlier = [last.question] if last and guard.may_send(last.question) else []
    looked_for = " ".join((*(b for b in ([last.question] if last else [])), question))
    ideas = [idea.key for idea in read(looked_for)]
    if not any(idea.startswith("=") for idea in ideas):  # no word of the subject in it
        yield Turn("nothing", related=saved.related)
        return
    shelf: library.Shelf = "vedas" if any(f"={v}" in ideas for v in companion.VEDIC) else "jyotish"
    hits = tuple(retrieve.retrieve(looked_for, shelf, GIVEN))
    if not hits or hits[0].coverage < ENOUGH:
        yield Turn("nothing", related=saved.related)
        return

    if use_ai and guard.may_send(question):
        name = _cache_key(question, earlier, language)
        with _lock:
            kept = _kept.get(name)
        if kept:
            yield Turn("ai", paragraphs=kept[0], hits=kept[1], related=saved.related)
            return
        if gemini.ready():
            yield Step(stage="ai")
            good: list[guard.Paragraph] = []
            complete = True
            try:
                for paragraph in _written(question, earlier, hits, language):
                    good.append(paragraph)
                    yield Step(paragraph=paragraph)
            except gemini.Unavailable:
                complete = False
            if good:
                turn = Turn("ai", paragraphs=tuple(good), hits=hits, related=saved.related)
                if complete:
                    with _lock:
                        _kept[name] = (turn.paragraphs, hits)
                        if len(_kept) > KEPT:
                            _kept.popitem(last=False)
                yield turn
                return
    shown = tuple(retrieve.as_passage(hit, looked_for) for hit in hits[:PASSAGES])
    yield Turn("passages", passages=shown, related=saved.related)


def cited(turn: Turn) -> Turn:
    """Only the passages that the paragraphs name, numbered again from 1."""
    used = sorted({n for p in turn.paragraphs for n in p.cites})
    number = {old: new for new, old in enumerate(used, 1)}
    return replace(
        turn,
        paragraphs=tuple(replace(p, cites=tuple(number[n] for n in p.cites)) for p in turn.paragraphs),
        hits=tuple(turn.hits[n - 1] for n in used),
    )
