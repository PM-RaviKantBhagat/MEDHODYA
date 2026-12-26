"""The scripts that record a review and measure the parts. Nothing here writes to the real record."""

import importlib.util
import json
import sys
from pathlib import Path

import pytest
from medhodya import rules
from medhodya.rules import Reviewer
from test_charts import BIRTH

SCRIPTS = Path(__file__).parents[2] / "scripts"
RULE = "brihat-jataka.moon.star.1"


def script(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def review(unreviewed, monkeypatch, tmp_path):
    module = script("apply_review")
    log = tmp_path / "reviews.jsonl"
    log.write_text("")
    monkeypatch.setattr(module, "LOG", log)
    monkeypatch.setattr(rules, "events", tuple)
    monkeypatch.setattr(
        rules,
        "reviewers",
        lambda: {"test-person": Reviewer("test-person", "Test Person", "Only in this test")},
    )

    def run(*options: str, **change) -> tuple[int, str]:
        rule = rules.candidates()[RULE]
        decision = {"rule": RULE, "digest": rule.digest, "action": "start_review"}
        file = tmp_path / "decisions.json"
        file.write_text(
            json.dumps([{**decision, "by": "test-person", "at": "2026-12-25T10:00:00Z", **change}])
        )
        monkeypatch.setattr(sys, "argv", ["apply_review.py", str(file), *options])
        return module.main(), log.read_text()

    run.module = module
    return run


def test_a_decision_is_checked_before_it_is_written(review, monkeypatch):
    assert review() == (0, "")
    monkeypatch.setattr(review.module, "TESTS", ["--version"])  # stands for tests that pass
    code, saved = review("--write")
    assert code == 0 and json.loads(saved)["rule"] == RULE


@pytest.mark.parametrize(
    "change",
    [{"by": "someone-else"}, {"digest": "0" * 64}, {"action": "approve"}, {"at": "2999-01-01T00:00:00Z"}, {"at": "now"}],
)  # fmt: skip
def test_a_wrong_decision_changes_nothing(review, change):
    assert review("--write", **change) == (1, "")


def test_failing_tests_take_the_decision_out_again(review, monkeypatch):
    monkeypatch.setattr(review.module, "TESTS", ["no-such-test.py"])
    assert review("--write") == (1, "")


def test_case_records_give_totals_only_and_keep_the_holdout_apart(client, tmp_path, capsys):
    evaluate = script("evaluate")
    met = {r.id for r in evaluate.build(evaluate.birth_of({"birth": BIRTH}), "chart", "en").rules}
    absent = next(name for name in rules.rules() if name not in met)
    one = next(iter(met))
    cases = [
        {
            "id": f"case-{n}",
            "birth": BIRTH,
            "labels": {"a": {one: True, absent: False}, "b": {one: n % 2 == 0}},
        }
        for n in range(20)
    ]
    file = tmp_path / "cases.jsonl"
    file.write_text("\n".join(json.dumps(c) for c in cases))
    kept = [c for c in cases if evaluate.held_out(c)]
    assert 0 < len(kept) < len(cases)
    evaluate.cases(file, holdout=True)
    held = capsys.readouterr().out
    evaluate.cases(file, holdout=False)
    rest = capsys.readouterr().out
    assert f"{len(kept)} of 20 (holdout)" in held and f"{20 - len(kept)} of 20" in rest
    assert "Rule application, birth time exact" in rest and "Reviewer agreement" in rest
    assert "1990" not in held + rest and "case-" not in held + rest


def test_a_bulk_approval_needs_a_registered_person_and_what_they_read(unreviewed, monkeypatch):
    make = script("approval_file").decisions
    at = "2026-12-25T10:00:00+05:30"
    with pytest.raises(rules.BadReview, match="reviewers.toml"):
        make([RULE], "test-person", at, "the sheet")
    people = {"test-person": Reviewer("test-person", "Test Person", "Only in this test")}
    monkeypatch.setattr(rules, "reviewers", lambda: people)
    for names, when, read in (([RULE], at, " "), ([RULE], "2026-12-25T10:00:00", "x"), (["none"], at, "x")):
        with pytest.raises(rules.BadReview):
            make(names, "test-person", when, read)
    made = make([RULE, RULE], "test-person", at, "the sheet")
    done = rules.replay([rules.read_event(d) for d in made], people)
    assert [name for name, r in done.items() if r.status == "active"] == [RULE]
    assert done[RULE].history[1].note == "the sheet"
