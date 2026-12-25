# Evaluation

`uv run python scripts/evaluate.py` measures the parts. **None of it measures whether Jyotish predicts events**, and MEDHODYA makes no claim that it does.

## Measured on 25 December 2026

| What | Result | What it shows |
|---|---|---|
| Same birth, same chart | 40 of 40 | The calculation repeats. Correctness is tested against Swiss Ephemeris instead |
| Right page in the first 8, search by word | 51.3% of 187 questions, MRR 0.308 | The old search |
| Right page in the first 8, word and meaning | 56.7%, MRR 0.322 | The search in use. Most of the gain comes from giving rare words more weight |
| Quotes in rules | 212 of 212 | The words stand on the page named |
| Quotes in written answers | 89 of 89 | The same |
| Statements about a person while no rule is approved | 0 | The gate holds |
| Rule application, reviewer agreement, handling of contradictions | Not measured | They need a reviewer |

The 187 questions were written for this project, and the word search was tuned on them. Real questions will do worse. "Right" means the page quoted in the written answer or the one beside it; another good page counts as a miss.

## Case records
A case is one real person's chart, used with their written consent, with a reviewer's marks on which rules apply. One JSON object on each line:

```json
{"id": "case-001",
 "birth": {"birth_date": "…", "local_time": "…", "accuracy": "exact", "latitude": 0, "longitude": 0, "timezone": "…"},
 "labels": {"reviewer-id": {"brihat-jataka.moon.star.1": true}}}
```

- **Keep the file out of this repository.** It is public, and a birth time and place can identify a person even without a name. The script prints totals only.
- `--cases FILE` measures without the holdout. `--holdout` measures the holdout alone.
- One case in five is held out. Its id decides, not a person. Look at the holdout once, for a finished version. If a rule is changed because of it, it is no longer a holdout.
- Results are split by how well the birth time is known.

## Before anyone may speak of accuracy
A study with a plan written down before it starts, statements that can turn out wrong, people who judge the outcome without seeing the chart, a comparison with chance and with someone else's chart, enough cases, and a statistician who did not build MEDHODYA. Until then, no page may give a percentage or say "accurate".
