import json
import logging
from collections.abc import Iterator
from itertools import chain
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from medhodya_engine import InvalidBirth
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from medhodya.ai import gemini
from medhodya.knowledge import chat, companion
from medhodya.limits import Limit
from medhodya.predict.report import Report
from medhodya.predict.topics import Topic, Years
from medhodya.routes.charts import Birth, explain, read
from medhodya.routes.library import Book, Passage

log = logging.getLogger("medhodya.companion")
router = APIRouter(prefix="/companion", tags=["companion"])

Language = Literal["hi", "en"]


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
    language: Language


class Source(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    book: Book
    page: int | None
    page_url: str
    text: str | None


class Reply(BaseModel):
    """`text` was written ahead of time. `passages` and `nothing` have none, and nothing is made up."""

    kind: Literal["answer", "boundary", "help", "passages", "nothing"]
    title: str | None
    text: str | None
    sources: list[Source]
    open_page: str | None
    reading: companion.Reading | None
    passages: list[Passage]
    all_words: bool
    related: list[str]


@router.get("/questions", dependencies=[Depends(Limit(60))])
def ready_questions(language: Language) -> list[str]:
    return [answer.ask[language] for answer in companion.answers().values() if answer.ready]


# The question is not stored or logged.
@router.post("/ask", dependencies=[Depends(Limit(30))])
def ask(asked: Question) -> Reply:
    reply = companion.ask(asked.question)
    answer, language = reply.answer, asked.language
    return Reply(
        kind=reply.kind,
        title=answer.ask[language] if answer else None,
        text=answer.text[language] if answer else None,
        sources=[Source.model_validate(quote) for quote in answer.quotes] if answer else [],
        open_page=answer.page if answer else None,
        reading=answer.reading if answer else None,
        passages=[Passage.model_validate(passage) for passage in reply.passages],
        all_words=reply.all_words,
        related=[other.ask[language] for other in reply.related],
    )


class Earlier(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
    kind: chat.Kind
    topic: Topic | None = None
    years: Years | None = None


class Said(BaseModel):
    """One question of a conversation. None of it is stored or logged.

    `before` comes from the person's device. `birth` is sent only while they have a chart connected, and
    never leaves this server. `use_ai` is true only after they agreed that Google may read the question.
    """

    model_config = ConfigDict(extra="forbid")
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
    language: Language
    before: Annotated[list[Earlier], Field(max_length=6)] = []
    birth: Birth | None = None
    topic: Topic | None = None
    use_ai: bool = False


class Paragraph(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    text: str
    cites: list[int]  # places in `sources`, from 1


class Turn(BaseModel):
    kind: chat.Kind
    title: str | None
    text: str | None  # written ahead of time
    paragraphs: list[Paragraph]  # worded by the AI from `sources`, and checked against them
    sources: list[Source]
    open_page: str | None
    passages: list[Passage]
    related: list[str]
    report: Report | None
    topic: Topic | None
    years: Years | None
    offer_chart: bool
    choices: list[Topic]


class Abilities(BaseModel):
    ai: bool  # whether an AI service can word answers here


def _turn(turn: chat.Turn, language: Language) -> Turn:
    turn, answer = chat.cited(turn), turn.answer
    quotes = [Source.model_validate(q) for q in answer.quotes] if answer else []
    named = [Source.model_validate(hit) for hit in turn.hits]
    return Turn(
        kind=turn.kind,
        title=answer.ask[language] if answer else None,
        text=answer.text[language] if answer else None,
        paragraphs=[Paragraph.model_validate(p) for p in turn.paragraphs],
        sources=quotes + named,
        open_page=answer.page if answer else None,
        passages=[Passage.model_validate(p) for p in turn.passages],
        related=[other.ask[language] for other in turn.related],
        report=turn.report,
        topic=turn.topic,
        years=turn.years,
        offer_chart=turn.offer_chart,
        choices=list(turn.choices),
    )


@router.get("/abilities", dependencies=[Depends(Limit(60))])
def abilities() -> Abilities:
    return Abilities(ai=gemini.ready())


class Feedback(BaseModel):
    """Whether an answer helped. The question and the answer are not asked for, so none can be kept."""

    model_config = ConfigDict(extra="forbid")
    kind: chat.Kind
    helpful: bool
    reason: Literal["wrong", "unclear", "source", "unsafe"] | None = None


@router.post("/feedback", status_code=204, dependencies=[Depends(Limit(20))])
def rate(given: Feedback) -> None:
    log.info("companion feedback", extra={"fields": given.model_dump()})


def _event(name: str, data: str) -> str:
    return f"event: {name}\ndata: {data}\n\n"


@router.post(
    "/chat",
    dependencies=[Depends(Limit(60, work=0.5))],
    response_class=StreamingResponse,
    responses={
        200: {
            "description": "Events: `stage` (books, chart, ai), `paragraph` (a Paragraph), and `turn` last.",
            "content": {"text/event-stream": {"schema": {"type": "string"}}},
            "model": Turn,
        }
    },
)
def converse(said: Said) -> StreamingResponse:
    steps = chat.take_turn(
        said.question,
        said.language,
        [chat.Before(**b.model_dump()) for b in said.before],
        read(said.birth) if said.birth else None,
        said.use_ai,
        said.topic,
    )
    try:
        first = next(steps)  # a wrong birth is refused before the answer has begun
        second = next(steps, None)
    except InvalidBirth as problem:
        raise explain(problem) from None

    def events() -> Iterator[str]:
        for step in chain((first,), (second,) if second else (), steps):
            yield _say(step, said.language)

    return StreamingResponse(events(), media_type="text/event-stream")


def _say(step: chat.Step | chat.Turn, language: Language) -> str:
    if isinstance(step, chat.Turn):
        return _event("turn", _turn(step, language).model_dump_json())
    if step.paragraph:
        return _event("paragraph", Paragraph.model_validate(step.paragraph).model_dump_json())
    return _event("stage", json.dumps(step.stage))
