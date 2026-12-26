"""Writes the decisions of a reviewer who approved many rules at once, for apply_review.py.

    uv run python scripts/approval_file.py --by ID --at 2026-12-26T10:00:00+05:30 --read "what they read" \\
        --school parashari --out decisions.json
    ... --rules FILE     instead of a school: the ids they approved, one on each line

For a reviewer who read the rules on paper or in a sheet and not at the desk (/review). It invents nothing:
the person must already be in reviewers.toml, and what they read and when is written into every approval.
Run it only on what that person has confirmed. Rules they rejected or changed go through the desk.
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from medhodya import rules


def decisions(names: list[str], by: str, at: str, read: str) -> list[dict[str, str]]:
    if by not in rules.reviewers():
        raise rules.BadReview(f"{by!r} is not in reviewers.toml. The founder adds people there")
    if datetime.fromisoformat(at).tzinfo is None or not read.strip():
        raise rules.BadReview("say when, with the time zone, and what the reviewer read")
    now = rules.rules()
    if unknown := [n for n in names if n not in now]:
        raise rules.BadReview(f"no such rule: {', '.join(unknown)}")
    waiting = [now[n] for n in dict.fromkeys(names) if now[n].status not in ("approved", "active")]
    return [
        {"rule": r.id, "digest": r.digest, "action": action, "by": by, "at": at}
        | ({"note": read} if action == "approve" else {})
        for r in waiting
        for action in ("start_review", "approve", "activate")
    ]


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    for name in ("--by", "--at", "--read"):
        parser.add_argument(name, required=True)
    parser.add_argument("--out", type=Path, required=True)
    which = parser.add_mutually_exclusive_group(required=True)
    which.add_argument("--school", action="append")
    which.add_argument("--rules", type=Path)
    options = parser.parse_args()
    if options.rules:
        names = options.rules.read_text("utf-8").split()
    else:
        names = [r.id for r in rules.rules().values() if r.tradition in options.school]
    try:
        made = decisions(names, options.by, options.at, options.read)
    except (rules.BadReview, ValueError) as problem:
        print(f"Nothing was written. {problem}", file=sys.stderr)
        return 1
    options.out.write_text(json.dumps(made, ensure_ascii=False, indent=1), "utf-8")
    print(f"{len(made) // 3} rules in {options.out}. Next: scripts/apply_review.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
