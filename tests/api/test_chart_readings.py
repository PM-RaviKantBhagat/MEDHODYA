"""What the books say of one chart: the words stand on their pages, and nothing we leave out comes back."""

import re
import tomllib
from datetime import datetime
from importlib.resources import files

import pytest
from medhodya.config import get_settings
from medhodya.knowledge import library
from medhodya.knowledge.readings import BOOK, candidates, entries
from medhodya_engine.readings import OWN_WORDS
from medhodya_engine.yogas import SEVEN
from test_charts import BIRTH, CHART

READINGS = "/api/v1/readings"
UNKNOWN = {**BIRTH, "local_time": None, "accuracy": "unknown"}
RAW = tomllib.loads((files("medhodya") / "data/readings.toml").read_text(encoding="utf-8"))["reading"]


@pytest.fixture(autouse=True)
def fresh_limits(monkeypatch):
    monkeypatch.setattr("medhodya.limits.time.monotonic", iter(range(0, 10**9, 61)).__next__)


@pytest.fixture(autouse=True)
def shown(monkeypatch, client):  # client: it sets the environment that the settings are read from
    monkeypatch.setattr(get_settings(), "show_candidate_readings", True)


def get(client, birth=BIRTH, language="en") -> dict:
    r = client.post(READINGS, json={"birth": birth, "language": language})
    assert r.status_code == 200, r.text
    return r.json()


def test_every_quote_stands_on_its_page():
    missing = []
    for raw in RAW:
        scan, verse = raw["at"]
        rows = library._db("jyotish").execute(
            "select text from passage join source on source.id = source_id where slug = ? and scan = ?",
            (BOOK, scan),
        )
        page = [" ".join(text.split()) for (text,) in rows]
        if not page or not any(raw.get("quote", "") in text for text in page):
            missing.append((raw["for"], verse))
    assert missing == []
    assert all(c.page for entry in entries().values() for c in entry.cited)


def test_every_place_a_chart_can_have_is_written():
    pairs = [f"{a}.with.{b}" for i, a in enumerate(SEVEN) for b in SEVEN[i + 1 :]]
    houses = [f"{p}.house.{h}" for p in SEVEN for h in range(1, 13)]
    own = [f"{p}.house.1.{lagna}" for p, signs in OWN_WORDS.items() for lagna in signs]
    signs = [f"{p}.sign.{s}" for p in SEVEN for s in range(1, 13)]
    stars, rising = [f"moon.star.{n}" for n in range(1, 28)], [f"rising.{s}" for s in range(1, 13)]
    dashas = [f"{p}.dasha" for p in SEVEN]
    odd = ["sun.sign.1.deep", "venus.house.pisces", "seventh.held"]
    assert set(entries()) == {*pairs, *houses, *own, *signs, *stars, *rising, *dashas, *odd}
    assert len([rule for raw in RAW for rule in raw["for"]]) == len(entries())  # none written twice


def test_wording():
    # We say nothing about these, and mark the verse instead.
    never = re.compile(
        r"\b(?:death|die|dies|disease|ill|illness|sick|blind|deaf|sons?|daughters?|child|children|caste|sexual"
        r"|bald|ugly|idiot)\b|मृत्यु|मौत|बीमार|रोग|अंध|बहर|संतान|पुत्र|बेट|जाति|कामुक"
    )
    for rule, entry in entries().items():
        assert entry.points or entry.partly, rule
        for p in entry.points:
            assert not never.search(p.text["en"]) and not never.search(p.text["hi"]), (rule, p.text)
            assert re.search("[\u0900-\u097f]", p.text["hi"]) and not re.search(
                "[\u0900-\u097f]", p.text["en"]
            )
        assert not never.search(entry.quote or ""), (rule, entry.quote)


def test_users_get_no_words_before_approval(client, monkeypatch):
    assert type(get_settings()).model_fields["show_candidate_readings"].default is False
    full = get(client)
    monkeypatch.setattr(get_settings(), "show_candidate_readings", False)
    report = get(client)
    assert report["withheld"] and not full["withheld"]
    assert report["rulers"] == {} and report["hidden"] == []
    places = lambda r: [(p["kind"], p["planets"], p["number"], p["cited"]) for p in r["passages"]]  # noqa: E731
    assert places(report) == places(full) != []
    for p in report["passages"]:
        assert not any(p[k] for k in ("points", "quote", "note", "standing", "good", "hard", "partly"))


def test_every_rule_is_a_candidate():
    records = candidates()
    assert len({r["id"] for r in records}) == len(records) == len(entries())
    assert {(r["status"], r["reviewer"], r["approved_at"]) for r in records} == {("candidate", None, None)}
    assert all(r["passages"] and r["passages"][0]["page"] for r in records)


def test_the_passages_are_the_charts_own(client):
    report, chart = get(client), client.post(CHART, json=BIRTH).json()
    placed = {
        (p["kind"], p["planets"][0]): p["number"] for p in report["passages"] if p["number"] and p["planets"]
    }
    for planet in SEVEN:
        assert placed["sign", planet] == chart["planets"][planet]["sign"]
        assert placed["house", planet] == chart["planets"][planet]["house"]
    assert placed["star", "moon"] == chart["planets"]["moon"]["nakshatra"]
    rising = next(p for p in report["passages"] if p["kind"] == "rising")
    assert rising["number"] == chart["ascendant"]["sign"]
    assert report["book"]["slug"] == BOOK and set(report["rulers"]) == {*SEVEN, "rahu", "ketu"}


def test_periods_are_the_charts_own_and_one_runs_now(client):
    report, chart = get(client), client.post(CHART, json=BIRTH).json()
    ours = {(p["lord"], p["start"], p["end"]) for p in chart["dasha"]["periods"]}
    assert {(p["lord"], p["start"], p["end"]) for p in report["periods"]} <= ours
    now = [p for p in report["periods"] if p["running"]]
    assert len(now) == 1 and len([p for p in now[0]["periods"] if p["running"]]) == 1
    past = [
        p
        for p in report["periods"]
        if datetime.fromisoformat(p["end"]) < datetime.fromisoformat(now[0]["start"])
    ]
    assert all(p["periods"] == [] for p in past)


def test_what_does_not_come_is_marked(client):
    for p in get(client)["passages"]:
        for point in p["points"]:
            assert point["comes"] == (p["hard" if point["mark"] == "hard" else "good"] != "none"
                                      or point["mark"] == "plain")  # fmt: skip


def test_both_languages_say_the_same(client):
    en, hi = get(client), get(client, language="hi")
    strip = lambda r: [[(x["area"], x["mark"]) for x in p["points"]] for p in r["passages"]]  # noqa: E731
    assert strip(en) == strip(hi)
    assert en["passages"][0]["points"][0]["text"] != hi["passages"][0]["points"][0]["text"]


def test_without_a_birth_time(client):
    report = get(client, UNKNOWN)
    assert not report["has_birth_time"] and report["periods"] == []
    assert {p["kind"] for p in report["passages"]} <= {"star", "sign", "with"}
    assert "rahu" not in report["rulers"]


def test_bad_births_are_refused_without_repeating_them(client):
    r = client.post(READINGS, json={"birth": {**BIRTH, "birth_date": "2990-01-01"}, "language": "en"})
    assert r.status_code == 422 and "2990" not in r.text


@pytest.mark.parametrize(
    "question, reading",
    [
        ("What is my future?", "all"),
        ("When will I get married?", "marriage"),
        ("When will I get a job?", "work"),
        ("How long will I live?", None),
        ("When will I have a child?", None),
        ("When will my illness get better?", None),
        ("Will I become rich?", None),
        ("Will I be healthy?", None),
        ("Will I get cancer?", None),
        ("Will I get pregnant?", None),
        ("Will I die soon?", None),
    ],
)
def test_the_companion_offers_ones_own_chart(client, question, reading):
    r = client.post("/api/v1/companion/ask", json={"question": question, "language": "en"}).json()
    assert r["reading"] == reading
