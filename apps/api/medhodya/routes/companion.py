from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, StringConstraints

from medhodya.knowledge import companion
from medhodya.limits import Limit
from medhodya.routes.library import Book, Passage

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
