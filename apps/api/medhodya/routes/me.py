from datetime import datetime
from typing import Annotated, Any, Literal

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from medhodya.auth import CurrentUser, RecentUser
from medhodya.services import account

router = APIRouter(prefix="/me", tags=["account"])

Language = Literal["hi", "en"]
Purpose = Literal["terms", "adult_declaration", "birth_data_storage", "ai_processing", "saved_preferences"]


class Me(BaseModel):
    id: str
    email: str | None
    display_name: str | None
    preferred_language: str
    created_at: datetime
    consents_needed: list[Purpose]


class MeChanges(BaseModel):
    model_config = ConfigDict(extra="forbid")
    display_name: Annotated[str, StringConstraints(strip_whitespace=True, max_length=80)] | None = None
    # Leave the field out to keep the current language; null is not a language.
    preferred_language: Language = "hi"


class ConsentRecord(BaseModel):
    purpose: Purpose
    granted: bool
    notice_version: str
    notice_language: str
    created_at: datetime


class Consents(BaseModel):
    notice_version: str
    needed: list[Purpose]
    history: list[ConsentRecord]


class NewConsents(BaseModel):
    model_config = ConfigDict(extra="forbid")
    purposes: Annotated[list[Purpose], Field(min_length=1, max_length=5)]
    granted: bool
    notice_version: str
    notice_language: Language


class Export(BaseModel):
    format: str
    exported_at: datetime
    account: dict[str, str | None]
    data: dict[str, list[dict[str, Any]]]


@router.get("")
def read_me(user: CurrentUser) -> Me:
    return Me.model_validate({**(row := account.get_me(user)), "id": str(row["id"])})


@router.patch("")
def change_me(user: CurrentUser, changes: MeChanges) -> Me:
    sent = changes.model_dump(exclude_unset=True)
    if "display_name" in sent:
        sent["display_name"] = sent["display_name"] or None
    row = account.update_me(user, sent)
    return Me.model_validate({**row, "id": str(row["id"])})


@router.delete("", status_code=204)
def delete_me(user: RecentUser) -> None:
    account.delete(user)


@router.get("/export")
def export_me(user: CurrentUser) -> Export:
    return Export.model_validate(account.export(user))


@router.get("/consents")
def read_consents(user: CurrentUser) -> Consents:
    return Consents.model_validate(account.list_consents(user))


@router.post("/consents", status_code=201)
def add_consents(user: CurrentUser, body: NewConsents) -> Consents:
    purposes = list(dict.fromkeys(body.purposes))
    return Consents.model_validate(
        account.add_consents(user, [*purposes], body.granted, body.notice_version, body.notice_language)
    )
