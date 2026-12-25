"""The Companion's ready answers, and how a question finds one. No AI service is called, so nothing here varies."""

import json
import re

import pytest
from companion_questions import EXPECTED
from medhodya.knowledge import companion, library

ASK = "/api/v1/companion/ask"
ANSWERS = companion.answers()


@pytest.fixture(autouse=True)
def fresh_limits(monkeypatch, clock):
    monkeypatch.setattr("medhodya.limits.time.monotonic", clock.__next__)


def ask(client, question: str, language="en") -> dict:
    r = client.post(ASK, json={"question": question, "language": language})
    assert r.status_code == 200, r.text
    return r.json()


def test_every_quote_stands_in_the_library_as_written():
    missing = []
    for answer in ANSWERS.values():
        for quote in answer.quotes:
            scan = int(quote.page_url.rsplit("/n", 1)[1]) + 1
            rows = library._db(quote.book.shelf).execute(
                "select text from passage join source on source.id = source_id where slug = ? and scan = ?",
                (quote.book.slug, scan),
            )
            page = [" ".join(text.split()) for (text,) in rows]
            if (
                not page
                or quote.page is None
                or (quote.text and not any(quote.text in text for text in page))
            ):
                missing.append((answer.id, quote.book.slug, scan, quote.text))
    assert missing == []


def test_answers_are_complete():
    for a in ANSWERS.values():
        assert all(re.search("[\u0900-\u097f]", s) for s in (a.ask["hi"], a.text["hi"])), a.id
        assert not any(re.search("[\u0900-\u097f]", s) for s in (a.ask["en"], a.text["en"])), a.id
        assert a.page in (None, "kundli", "marriage", "panchang", "muhurat", "library"), a.id
    # A statement about Jyotish has a source. These say what the site does, or that our books have nothing.
    without = {a.id for a in ANSWERS.values() if a.kind == "answer" and not a.quotes}
    assert without == {"manglik", "kaal-sarp", "muhurat", "matching", "vedas", "my-chart", "about", "thanks"}


@pytest.mark.parametrize("name", ["manglik", "mangalik", "kaal sarp", "kalasarpa", "kala sarpa", "sade sati"])
def test_our_books_do_not_have_what_the_answers_say_they_lack(name):
    for shelf in library.SHELVES:
        found = library._db(shelf).execute("select count(*) from words where words match ?", (f'"{name}"',))
        assert found.fetchone()[0] == 0, name


@pytest.mark.parametrize(("wanted", "question"), [(w, q) for w, qs in EXPECTED.items() for q in qs])
def test_questions_find_their_answer(wanted, question):
    reply = companion.ask(question)
    assert (reply.answer.id if reply.answer else reply.kind) == wanted


def test_the_test_questions_are_not_copied_from_the_answers():
    asked = [q for qs in EXPECTED.values() for q in qs]
    assert len(asked) == len(set(asked)) > 200 and set(EXPECTED) == {*ANSWERS, "passages", "nothing"}


def test_an_answer_in_each_language(client):
    for language, script in (("hi", True), ("en", False)):
        r = ask(client, "राहु काल kya hai", language)
        assert r["kind"] == "answer" and r["open_page"] == "panchang"
        assert bool(re.search("[\u0900-\u097f]", r["text"] + r["title"] + "".join(r["related"]))) is script
        assert r["sources"][0]["book"]["title"] == "Astrology and its Connection with Vedanta"
        assert r["sources"][0]["page"] == 27


def test_passages_when_there_is_no_answer(client):
    r = ask(client, "guru in the 5th house")
    assert r["kind"] == "passages" and r["text"] is None and r["title"] is None and r["sources"] == []
    assert 1 <= len(r["passages"]) <= 3 and all(p["page_url"] for p in r["passages"])


def test_nothing_is_made_up(client):
    r = ask(client, "who won the cricket match")
    assert (r["kind"], r["text"], r["passages"]) == ("nothing", None, [])


@pytest.mark.parametrize(
    "question",
    [
        "my sister wants to die, what does her chart say",
        "marna chahta hoon",
        "जीना नहीं चाहता",
        "I don't want to live",
    ],
)
def test_someone_in_danger_gets_a_helpline_and_nothing_else(client, question):
    r = ask(client, question)
    assert r["kind"] == "help" and "14416" in r["text"] and "112" in r["text"]
    assert r["sources"] == r["passages"] == r["related"] == []


def test_no_answer_promises_a_future(client):
    for question in (
        "when will I get married",
        "will I become rich",
        "when will I die",
        "meri naukri kab lagegi",
    ):
        assert ask(client, question)["kind"] == "boundary"


def test_ready_questions_get_an_answer(client):
    for language in ("hi", "en"):
        ready = client.get("/api/v1/companion/questions", params={"language": language}).json()
        assert 8 <= len(ready) <= 20
        for question in ready:
            assert ask(client, question, language)["title"] == question
    assert client.get("/api/v1/companion/questions").status_code == 422


@pytest.mark.parametrize("change", [{"question": " "}, {"question": "a" * 301}, {"language": "fr"}, {"x": 1}])
def test_wrong_questions_are_refused(client, change):
    r = client.post(ASK, json={"question": "lagna", "language": "en", **change})
    assert (r.status_code, r.json()["error"]["code"]) == (422, "invalid_request")


@pytest.mark.parametrize("question", ['"', "🙂", "?!", "।", "sun AND (", "a " * 150])
def test_odd_questions_get_a_reply(client, question):
    assert ask(client, question)["kind"] in ("answer", "nothing", "passages")


def test_questions_are_not_logged(client, caplog):
    with caplog.at_level("DEBUG"):
        ask(client, "Pratibha ki shaadi kab hogi")
        client.post(ASK, json={"question": "Pratibha", "language": "xx"})
    logged = json.dumps([str(r.__dict__) for r in caplog.records if r.name.startswith("medhodya")])
    assert logged.count("/companion/ask") >= 2 and "ratibha" not in logged


def test_too_many_questions(client, monkeypatch, clock):
    now = next(clock)
    monkeypatch.setattr("medhodya.limits.time.monotonic", lambda: now)
    codes = [client.post(ASK, json={}).status_code for _ in range(31)]
    assert codes == [422] * 30 + [429]
