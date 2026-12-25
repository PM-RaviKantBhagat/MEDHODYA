"""The Library's files, and the search in them. Neither needs the database or an account."""

import re
import tomllib
from pathlib import Path

import pytest
from medhodya.knowledge import library
from medhodya.knowledge.words import read

SEARCH = "/api/v1/library/search"
BOOKS = tomllib.loads((Path(__file__).parents[2] / "scripts/library_books.toml").read_text(encoding="utf-8"))[
    "book"
]


@pytest.fixture(autouse=True)
def fresh_limits(monkeypatch, clock):
    monkeypatch.setattr("medhodya.limits.time.monotonic", clock.__next__)


def find(client, query: str, shelf="jyotish", page=1) -> dict:
    r = client.post(SEARCH, json={"query": query, "shelf": shelf, "page": page})
    assert r.status_code == 200, r.text
    return r.json()


def text(passage: dict) -> str:
    return "".join(part["text"] for part in passage["parts"])


def test_every_listed_book_is_there(client):
    listed = client.get("/api/v1/library/books").json()
    assert [(b["shelf"], b["slug"], b["year"], b["url"]) for b in listed] == [
        (b["shelf"], b["slug"], b["year"], b["url"]) for b in BOOKS
    ]
    # Old prints only, and none of GRETIL's files, which need written permission.
    assert all(b["year"] <= 1930 and b["url"].startswith("https://archive.org/details/") for b in listed)


@pytest.mark.parametrize("shelf", library.SHELVES)
def test_passages_are_sound(shelf):
    db = library._db(shelf)
    rows = db.execute(
        "select slug, page, scan, text from passage join source on source.id = source_id"
    ).fetchall()
    assert len(rows) > 5000
    scans = {b["slug"]: b["scans"] for b in BOOKS}
    assert all(any(a <= scan <= b for a, b in scans[slug]) for slug, _, scan, _ in rows)
    assert sum(page is not None for _, page, _, _ in rows) > 0.85 * len(rows)
    assert not [t for *_, t in rows if re.search(r"[\x00-\x08]|<\w+", t) or not 40 <= len(t) <= 1200]


def test_the_two_shelves_do_not_mix(client):
    for shelf in library.SHELVES:
        assert {p["book"]["shelf"] for p in find(client, "sun", shelf)["passages"]} == {shelf}


@pytest.mark.parametrize(
    "queries", [("शनि", "shani", "Saturn"), ("राजयोग", "raj yog", "Rajayoga"), ("ग्रहण", "grahan", "eclipses")]
)
def test_the_same_idea_is_found_in_any_spelling(client, queries):
    first, *others = (find(client, q) for q in queries)
    assert first["total"] > 0 and first["all_words"]
    assert all(other == first for other in others)


@pytest.mark.parametrize(
    ("query", "words"),
    [
        ("दशम भाव में शनि", ("saturn", "10th")),
        ("adhik maas", ("adhika",)),
        ("lord of the ninth house", ("lord", "9th")),
        ("lunar eclipse shadow of the earth", ("shadow", "earth")),
    ],
)
def test_the_first_passage_fits(client, query, words):
    first = text(find(client, query)["passages"][0]).lower()
    assert all(w in first for w in words), first


def test_a_passage_carries_its_page_and_scan(client):
    found = find(client, "hides the solar disc like a cloud")["passages"][0]
    assert (found["book"]["slug"], found["page"]) == ("brihat-samhita", 23)
    assert found["page_url"] == "https://archive.org/details/b29353130/page/n42"  # scan 43, counted from 0
    assert any(p["found"] and p["text"].lower() == "cloud" for p in found["parts"])


def test_pages_of_results(client):
    pages = [find(client, "planet", page=n) for n in (1, 2, 10)]
    assert [len(p["passages"]) for p in pages] == [10, 10, 10] and pages[0]["total"] == library.MOST
    assert pages[0]["passages"][0] != pages[1]["passages"][0]


def test_what_is_not_there_is_said(client):
    assert find(client, "qqqzzz") == {"passages": [], "total": 0, "all_words": False}
    some = find(client, "saturn qqqzzz")
    assert some["passages"] and not some["all_words"]
    unknown = find(client, "शनि कखगघ")  # a Hindi word with no English one known: not passed over in silence
    assert unknown["passages"] and not unknown["all_words"]


@pytest.mark.parametrize(
    "query",
    ['""', "sun AND (", "NEAR(sun moon)", "text:sun*", "'; drop table passage; --", "-- ^", "।।", "🙂🙂"],
)
def test_nothing_typed_breaks_the_search(client, query):
    assert set(find(client, query)) == {"passages", "total", "all_words"}


@pytest.mark.parametrize(
    "change", [{"query": "a"}, {"query": "a" * 201}, {"shelf": "gretil"}, {"page": 0}, {"page": 11}, {"x": 1}]
)
def test_wrong_searches_are_refused(client, change):
    r = client.post(SEARCH, json={"query": "sun", **change})
    assert (r.status_code, r.json()["error"]["code"]) == (422, "invalid_request")


def test_searches_are_not_logged(client, caplog):
    with caplog.at_level("DEBUG"):
        find(client, "Kemadruma")
        client.post(SEARCH, json={"query": "Kemadruma", "page": 99})
    logged = str([r.__dict__ for r in caplog.records if r.name.startswith("medhodya")])
    assert logged.count("/library/search") >= 2 and "emadruma" not in logged


def test_too_many_searches(client, monkeypatch, clock):
    now = next(clock)
    monkeypatch.setattr("medhodya.limits.time.monotonic", lambda: now)
    codes = [client.post(SEARCH, json={}).status_code for _ in range(61)]
    assert codes == [422] * 60 + [429]


def test_ideas():
    def keys(q):
        return [i.key for i in read(q)]

    assert keys("शनि की दृष्टि") == keys("shani ki drishti") == keys("aspect of Saturn")[::-1]
    assert keys("nakshatron") == keys("नक्षत्रों") == keys("nakshatras")
    assert keys("क्या है") == keys("what is it") == []
