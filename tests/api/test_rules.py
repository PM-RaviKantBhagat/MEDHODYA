"""The approval gate. Only a named person can let a rule speak about someone's chart."""

import json
from dataclasses import replace
from pathlib import Path

import pytest
from medhodya import rules
from medhodya.config import get_settings
from medhodya.rules import BadReview, Event, Reviewer
from test_charts import BIRTH

ROOT = Path(__file__).parents[2]
PEOPLE = {"test-person": Reviewer("test-person", "Test Person", "Only in this test")}
REGISTERED, SCHOOLS = rules.reviewers, rules.traditions  # the real ones, before `unreviewed`
RULE = "brihat-jataka.moon.star.1"


@pytest.fixture(autouse=True)
def as_for_users(stack, unreviewed, monkeypatch, clock):
    monkeypatch.setattr("medhodya.limits.time.monotonic", clock.__next__)
    monkeypatch.setattr(get_settings(), "show_candidate_readings", False)


def event(rule: rules.Rule, action: rules.Action, **more) -> Event:
    return Event(rule.id, rule.digest, action, "test-person", "2026-12-25T10:00:00+00:00", **more)


def after(*actions: rules.Action, rule: str = RULE) -> rules.Rule:
    now = rules.candidates()[rule]
    for action in actions:
        now = rules.apply(now, event(now, action, note="why"), PEOPLE)
    return now


def test_no_rule_is_approved_without_a_registered_persons_decision(monkeypatch):
    recorded = rules.replay(rules.events(), REGISTERED())  # raises on a decision by anyone else
    monkeypatch.setattr(rules, "rules", lambda: recorded)
    monkeypatch.setattr(rules, "traditions", SCHOOLS)
    decided = {e.rule for e in rules.events()}
    for name, rule in recorded.items():
        assert name in decided or rule.status in ("candidate", "evidence_verified")
        assert rule.status not in ("approved", "active") or rule.reviewer in REGISTERED()
        assert not rules.shown(name) or rule.status == "active"


def test_an_approval_the_founder_reported_says_so():
    """The Jyotishi did not use the desk. The record must not look as if he had."""
    notes = {e.note for e in rules.events() if e.by == "reviewer-1" and e.action == "approve"}
    assert notes and all(note.startswith("Reported by the founder") for note in notes)


def test_nobody_is_named_to_readers_without_their_agreement(client, monkeypatch):
    monkeypatch.setattr(rules, "reviewers", REGISTERED)
    monkeypatch.setattr(rules, "traditions", SCHOOLS)
    recorded = rules.replay(rules.events(), REGISTERED())
    monkeypatch.setattr(rules, "rules", lambda: recorded)
    report = client.post("/api/v1/reports", json={"birth": BIRTH, "topic": "chart", "language": "en"})
    assert report.status_code == 200, report.text
    assert report.json()["review"]["approved"] > 0
    texts = [(ROOT / f"apps/web/messages/{language}.json").read_text("utf-8") for language in ("en", "hi")]
    for person in REGISTERED().values():
        if not person.public:
            said = " ".join([report.text, *texts])
            assert person.name not in said and person.id not in said


def test_the_whole_way_to_a_reader(monkeypatch):
    done = after("start_review", "approve", "activate")
    assert (done.status, done.reviewer, done.approved_at) == (
        "active",
        "test-person",
        "2026-12-25T10:00:00+00:00",
    )
    assert [e.action for e in done.history] == ["start_review", "approve", "activate"]
    monkeypatch.setattr(rules, "rules", lambda: {**rules.candidates(), RULE: done})
    assert not rules.shown(RULE)  # approved, but its school is not one that is shown
    monkeypatch.setattr(rules, "traditions", lambda: frozenset({"varahamihira"}))
    assert rules.shown(RULE)
    for other in ("approve", "start_review"):
        with pytest.raises(BadReview):
            rules.apply(done, event(done, other), PEOPLE)
    assert rules.apply(done, event(done, "revoke", note="a doubt"), PEOPLE).status == "revoked"


@pytest.mark.parametrize("skip", [["approve"], ["activate"], ["start_review", "activate"], ["revoke"]])
def test_no_step_can_be_skipped(skip):
    with pytest.raises(BadReview, match="cannot"):
        after(*skip)


def test_only_a_registered_person_decides():
    rule = rules.candidates()[RULE]
    for who in ("claude", "gemini", "", "script"):
        with pytest.raises(BadReview, match="not in reviewers"):
            rules.apply(rule, replace(event(rule, "start_review"), by=who), PEOPLE)


def test_new_words_need_a_new_approval():
    approved = after("start_review", "approve")
    changed = replace(approved, interpretation=({**approved.interpretation[0], "en": "something else"},))
    with pytest.raises(BadReview, match="words have changed"):
        rules.apply(changed, event(approved, "activate"), PEOPLE)
    review = after("start_review")
    line = {"area": "nature", "mark": "good", "en": "wise", "hi": "ज्ञानी"}
    edited = rules.apply(review, event(review, "edit", points=(line,)), PEOPLE)
    assert (edited.version, edited.status, edited.interpretation) == (2, "evidence_verified", (line,))
    excepted = rules.apply(edited, event(edited, "add_exception", exception="unless"), PEOPLE)
    assert (excepted.version, excepted.exceptions, excepted.status) == (3, ("unless",), "evidence_verified")
    with pytest.raises(BadReview):
        rules.apply(review, event(review, "edit", points=({"en": "no Hindi"},)), PEOPLE)


def test_conflicts_name_real_rules_and_refusals_give_a_reason():
    rule = after("start_review")
    flagged = rules.apply(rule, event(rule, "flag_conflict", conflicts=("yoga.hamsa",)), PEOPLE)
    assert "yoga.hamsa" in flagged.contradictions
    for bad in (
        event(rule, "flag_conflict", conflicts=("made.up",)),
        event(rule, "flag_conflict"),
        event(rule, "reject"),
    ):
        with pytest.raises(BadReview):
            rules.apply(rule, bad, PEOPLE)


def test_an_approval_ends_by_itself_when_the_file_changes():
    rule = rules.candidates()[RULE]
    stale = replace(event(rule, "start_review"), digest="0" * 64)
    assert rules.replay([stale], PEOPLE, strict=False)[RULE] == rule
    with pytest.raises(BadReview):
        rules.replay([stale], PEOPLE)


def test_a_house_is_not_read_without_the_verse_on_its_share(monkeypatch):
    house = next(r for r in rules.candidates().values() if r.category == "houses")
    monkeypatch.setattr(rules, "traditions", lambda: frozenset({"varahamihira", "siddhanta"}))
    active = {house.id: replace(house, status="active")}
    monkeypatch.setattr(rules, "rules", lambda: {**rules.candidates(), **active})
    assert not rules.shown(house.id)
    active |= {n: replace(rules.candidates()[n], status="active") for n in house.needs_rules}
    assert rules.shown(house.id)


@pytest.mark.parametrize("language", ["en", "hi"])
def test_a_reviewer_approves_the_words_the_pages_show(language):
    messages = json.loads((ROOT / f"apps/web/messages/{language}.json").read_text("utf-8"))
    for name, yoga in messages["yogas"]["list"].items():
        if "says" not in yoga:  # only its place in the chart is named
            continue
        rule = rules.candidates()[f"yoga.{name}"]
        assert [p[language] for p in rule.interpretation] == [yoga["says"]], name
        assert rule.condition[language] == yoga["rule"], name
    work, book = rules.candidates()["brihat-jataka.work.tenth"], messages["reports"]["career"]["book"]
    said = " ".join(p[language] for p in work.interpretation)
    assert all(text in said for text in book["person"].values())


def test_the_desk_can_be_read_and_changes_nothing(client):
    desk = client.get("/api/v1/review/rules").json()
    assert len(desk["rules"]) == len(rules.rules()) and desk["traditions"] == ["parashari"]
    assert not any(r["shown_to_users"] or r["reviewer"] for r in desk["rules"])
    pages = client.get("/api/v1/review/pages", params={"rule": RULE}).json()
    assert any("popular, skilled in work" in p["text"] for p in pages["cited"])
    assert all(p["book"]["slug"] != "brihat-jataka" for p in pages["elsewhere"])
    assert client.get("/api/v1/review/pages", params={"rule": "made.up"}).json() == {
        "cited": [],
        "elsewhere": [],
    }
    for method in ("post", "put", "patch", "delete"):
        assert client.request(method, "/api/v1/review/rules").status_code == 405
