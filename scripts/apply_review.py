"""Adds a reviewer's decisions to the record.

    uv run python scripts/apply_review.py medhodya-review.json          checks and says what would change
    uv run python scripts/apply_review.py medhodya-review.json --write  adds them, if the rule tests pass

The file comes from the reviewer's desk (/review). Read it with the reviewer before writing: the script checks
that a registered person is named and that the words have not changed, and cannot check who made the file.
Commit the change under a person's name. An AI may run the check, and must not write or make up a decision.
"""

import argparse
import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from medhodya import rules

LOG = Path(rules.__file__).parents[1] / "data/rules/reviews.jsonl"
TESTS = ["tests/api/test_rules.py", "tests/api/test_reports.py", "tests/engine/test_readings.py"]


def read(raw: list[dict[str, Any]]) -> list[rules.Event]:
    events = [rules.read_event(r) for r in raw]
    for e in events:
        try:
            at = datetime.fromisoformat(e.at)
        except ValueError:
            raise rules.BadReview(f"{e.rule}: {e.at!r} is not a time") from None
        if at.tzinfo is None or at > datetime.now(UTC):
            raise rules.BadReview(f"{e.rule}: the time {e.at} has no zone, or is still to come")
    return events


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("file", type=Path)
    parser.add_argument("--write", action="store_true")
    options = parser.parse_args()
    raw = json.loads(options.file.read_text("utf-8"))
    try:
        before = rules.replay(rules.events(), rules.reviewers())
        after = rules.replay([*rules.events(), *read(raw)], rules.reviewers())
    except rules.BadReview as problem:
        print(f"Nothing was changed. {problem}", file=sys.stderr)
        return 1
    for name in dict.fromkeys(r["rule"] for r in raw):
        old, new = before[name], after[name]
        print(f"{name}: {old.status} (version {old.version}) -> {new.status} (version {new.version})")
        if new.status == "active" and new.tradition not in rules.traditions():
            print(f"  stays hidden: {new.tradition!r} is not a school that is shown (reviewers.toml)")
    if not options.write:
        print("Checked only. Add --write to record it.")
        return 0
    saved = LOG.read_text("utf-8")
    lines = "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in raw)
    LOG.write_text(saved + lines, "utf-8")
    if subprocess.run([sys.executable, "-m", "pytest", *TESTS]).returncode:
        LOG.write_text(saved, "utf-8")
        print("The tests failed, so the decisions were taken out again.", file=sys.stderr)
        return 1
    print(f"{len(raw)} decisions recorded in {LOG}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
