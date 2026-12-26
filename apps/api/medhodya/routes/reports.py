from fastapi import APIRouter, Depends
from medhodya_engine import InvalidBirth
from pydantic import BaseModel, ConfigDict

from medhodya.limits import Limit
from medhodya.predict.report import Language, Report, build
from medhodya.predict.topics import Topic, Years
from medhodya.routes.charts import Birth, explain, read

router = APIRouter(tags=["reports"])


class ReportAsked(BaseModel):
    """Used for one report. It is not stored or logged."""

    model_config = ConfigDict(extra="forbid")
    birth: Birth
    topic: Topic
    language: Language
    years: Years | None = None
    partner: Birth | None = None  # for marriage only: adds the Ashtakoota points


@router.post("/reports", dependencies=[Depends(Limit(10, work=0.8))])
def give_report(asked: ReportAsked) -> Report:
    birth = read(asked.birth)
    partner = read(asked.partner) if asked.partner and asked.topic == "marriage" else None
    try:
        return build(birth, asked.topic, asked.language, asked.years, partner)
    except InvalidBirth as problem:
        raise explain(problem) from None
