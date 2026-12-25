from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from medhodya.knowledge import library
from medhodya.limits import Limit

router = APIRouter(prefix="/library", tags=["library"])

LAST_PAGE = library.MOST // library.PAGE


class Book(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    slug: str
    shelf: Literal["jyotish", "vedas"]
    title: str
    author: str
    translator: str | None
    year: int
    url: str


class Part(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    text: str
    found: bool


class Passage(BaseModel):
    """Read from an old print by a computer. No Jyotishi has reviewed it."""

    model_config = ConfigDict(from_attributes=True)
    book: Book
    page: int | None
    page_url: str
    parts: list[Part]


class Search(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=200)]
    shelf: Literal["jyotish", "vedas"] = "jyotish"
    page: Annotated[int, Field(ge=1, le=LAST_PAGE)] = 1


class Found(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    passages: list[Passage]
    total: int
    all_words: bool


@router.get("/books", dependencies=[Depends(Limit(60))])
def list_books() -> list[Book]:
    return [Book.model_validate(book) for book in library.books().values()]


# POST, so that what people look for stays out of addresses and access logs.
@router.post("/search", dependencies=[Depends(Limit(60))])
def search(wanted: Search) -> Found:
    return Found.model_validate(library.search(wanted.query, wanted.shelf, wanted.page))
