# MEDHODYA: working rules

Free Vedic Jyotish platform, Hindi and English. Read `docs/SYSTEM_ARCHITECTURE.md` first. The founder, Ravi, approves each phase and every decision on cost, licensing, privacy, security or architecture.

## Never
- Let an AI model produce or change a planetary position, Dasha, score or Muhurat time.
- Fill a Jyotish table or rule from memory. It needs a cited passage and a human reviewer.
- Invent a citation, page, verse, test result or deployment URL.
- Import API, database or AI code into `packages/engine`.
- Ship Swiss Ephemeris or any AGPL package. It is a developer-side comparison only.
- Put birth data, message text or tokens in logs, fixtures or bug reports.
- Edit an approved rule or a finished chart run. Create a new version.

## Always
- Change a convention only by adding a new file in `packages/engine/medhodya_engine/conventions/`, never by editing a released one.
- Add every interface string to both `hi.json` and `en.json`.
- Add a two-user access test with each new table or endpoint.
- Mark unfinished features as unavailable.
- Update the matching document in the same pull request.
- Report failing tests plainly.

## Status
Phase 1 (foundation) is built. The engine calculates positions, Lagna, houses, Nakshatra, Pada, D1, D9, D10 and Vimshottari Dasha; the Kundli page shows them for birth details that are used once and not saved. The engine also has the other divisional charts except D40 and D45, and transits. It also lists Yogas, Mangal Dosha, Ashtakavarga and Shadbala. The Career page shows positions and periods, and Life Journey lists Dasha periods. The Panchang page shows one day at one place. The marriage page gives Ashtakoota points for two births, not reviewed yet. The Muhurat page finds times for eight occasions, not reviewed yet. The Library searches 20 old books, and the Companion gives answers written ahead of time from them; neither is reviewed yet. Kundli, Career, Life Journey and Marriage also name the places in the chart that Brihat Jataka speaks of (`readings`). The Reports page and the Companion's chat read a chart too. What any book says of a person is withheld, rule by rule, until a registered reviewer approves it (`apps/api/medhodya/rules`). All 307 rules are active since 26 December 2026, on the founder's report that a Jyotishi approved them. `/review` is the reviewer's desk. Google's Gemini can word general answers, only with a key and the person's yes. Chats stay on the person's device. On 25 December 2026 the founder approved building the remaining features, one pull request each. Public launch and any paid service still need the founder.

## Commands
| Command | Does |
|---|---|
| `npm start` | Runs everything locally. Add `-- --production` for an optimised build |
| `npm run check:web` | Hindi and English strings, lint, types |
| `npm run check:python` | Lint, format, types, engine import rule |
| `npm run test:api` | Database and API tests. Needs the local stack: `npm run db:start` |
| `npm run test:engine` | Engine tests with 200 reference charts. No database needed |
| `npm run chart -- 1990-05-17 06:30 18.52 73.86` | Prints one chart, for comparing with another program |
| `npm run test:e2e` | Browser journeys with accessibility checks. Uses a running site if there is one, so restart it after changes, with `MEDHODYA_SHOW_CANDIDATE_READINGS=true` |
| `uv run python scripts/evaluate.py` | Measures search, citations and rules: `docs/EVALUATION.md` |
| `npm run db:reset` | Rebuilds the local database from the migrations |
| `npm run openapi` | Rewrites `docs/openapi.json` after an API change |

## Where things go
- Jyotish rule or table: its passage in `docs/RULE_SOURCES.md`, marked as not reviewed on the page until a named reviewer approves it.
- New table: a new file in `supabase/migrations/` (never edit a merged one), then `tests/security/test_tables.py`, `tests/seed.py` and `EXPORT_TABLES`. Tests fail until all are updated.
- New endpoint: add it to the two-user test in `tests/api/test_account.py`.
- New public endpoint: add it to `PUBLIC` in the same file, give it a `Limit`, and test it in `tests/api/test_charts.py`.
- Birthplaces: `scripts/build_places.py` rebuilds `apps/api/medhodya/data/places.tsv.gz`. Corrected Hindi names go in that script.
- Library book: `scripts/library_books.toml`, then `python -I scripts/build_library.py FOLDER` (see `docs/KNOWLEDGE_ARCHITECTURE.md`).
- Reading of a chart: the rule in `packages/engine/medhodya_engine/readings.py` (new rules version), its words in `apps/api/medhodya/data/readings.toml` in both languages, with scan and verse. It stays a candidate, hidden from users, until approved. Nothing on death, illness, children or caste.
- Rule approval: only `scripts/apply_review.py` adds to `data/rules/reviews.jsonl`, from a file a registered person made, or `scripts/approval_file.py` when the founder reports an approval; the note must then say so. Never write or invent a decision, and never add a name to `reviewers.toml` without the founder.
- Long summary at the end of a result page: build it from the parts in `apps/web/src/components/readings/summary.tsx`. It repeats approved statements and calculated facts, and adds none.
- Report: `apps/api/medhodya/predict/`. Every statement about a person goes through `rules.shown()`.
- Anything sent to an AI service: through `ai/guard.py`. Never birth details, chart facts of a person or a personal question.
- Companion answer: `apps/api/medhodya/data/answers.toml`, with quotes checked against the page image, and questions in `tests/api/companion_questions.py`. A spelling: `data/glossary.txt` beside it.
- New error: `ErrorCode` in the API and `errors` in both dictionaries.
- Changed terms or privacy text: new `NOTICE_VERSION` in the API and `legal-page.tsx`. Users are then asked to agree again.
