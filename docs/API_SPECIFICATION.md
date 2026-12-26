# API specification

Base path `/api/v1`. JSON, UTF-8. [`openapi.json`](openapi.json) is generated from the code and covers what exists today; a test fails if it is out of date. This page is the plan for the rest.

| Method and path | Access | Phase | Notes |
|---|---|---|---|
| GET `/health` | Public | 1 | Version, database reachable |
| GET, PATCH `/me`; DELETE `/me` | User | 1 | DELETE needs a password sign-in within the last 10 minutes |
| GET `/me/export` | User | 1 | All own data as JSON |
| GET, POST `/me/consents` | User | 1 | Append-only. The notice version must be the current one |
| POST `/places/search` | Public, limited | 2 | Birthplace search, 8 results. **Built.** POST, so a birthplace never sits in a web address or a host's request log |
| POST, GET `/profiles`; GET, PATCH, DELETE `/profiles/{id}` | User | 2 | |
| POST `/charts/calculate` | User or guest | 2 | **Built for guests:** inline birth data, nothing saved. Includes Vimshottari Dasha to the third level, and Yogas with Mangal Dosha. With `birth_profile_id`: later |
| GET `/charts/{id}` | User | 3 | |
| GET `/charts/{id}/divisional?division=9` | User | 3 | |
| GET `/charts/{id}/dashas?level=&parent=` | User | 4 | Deeper levels on request |
| GET `/charts/{id}/yogas`, `/charts/{id}/doshas` | User | 4 | |
| POST `/matching` | Public, limited | 5 | **Built.** Two births in, eight Kootas out. Nothing is saved |
| POST `/compatibility`; GET `/compatibility/{id}` | User | 5 | |
| POST `/career-analysis`; GET `/career-analysis/{id}` | User | 6 | |
| POST `/panchang` | Public, limited | 7 | **Built.** Date and place in, one day out. POST, so a location never sits in a web address |
| POST `/muhurat` | Public, limited | 7 | **Built.** An occasion, a place and up to 92 days in; the times that pass, and why other days are closed, out. Nothing is saved |
| POST `/career-analysis` | Public, limited | 7 | **Built.** Birth details in; positions, what Brihat Jataka chapter 10 says about work, and the Dasha periods of the next 5 and 10 years out. The book's words are withheld until its rules are approved (`work_withheld`). Nothing is saved |
| POST `/life-journey` | Public, limited | 7 | **Built.** Birth details in; Mahadasha periods of the past 15 and next 1, 5 and 10 years out, from our own engine. Nothing is saved or sent to another service |
| GET `/library/books`; POST `/library/search` | Public, limited | 8 | **Built.** Words and a shelf (`jyotish` or `vedas`) in; passages with book, page and scan out. POST, so a search never sits in a web address |
| POST `/readings` | Public, limited | 7 | **Built, without AI. The words are withheld until a Jyotishi approves the rules** (`withheld: true`): only the places in the chart that Brihat Jataka speaks of, the pages, and the Dasha dates of the past 15 and next 10 years come out. With `MEDHODYA_SHOW_CANDIDATE_READINGS=true` it also gives what the passages say and how each planet acts in its Dasha. Nothing is saved |
| GET `/companion/questions`; POST `/companion/ask` | Public, limited | 9 | **Built, without AI.** A question in; a stored answer with its quotes, or the closest passages, out. Nothing is saved |
| POST `/companion/chat`; GET `/companion/abilities`; POST `/companion/feedback` | Public, limited | 9 | **Built.** One turn of a conversation, as server-sent events: `stage`, `paragraph` (already checked), then `turn` with the whole answer. The page sends the last few questions, and the birth only if the person connected a chart. Feedback logs a kind and a choice |
| POST `/reports` | Public, limited | 6 | **Built.** A birth, a subject and, for the years ahead, 1, 5 or 10 years in; positions, periods, transits, passages, approved statements for and against, and what is missing, out |
| GET `/review/rules`, `/review/pages`; POST `/review/try` | Public, limited | 8 | **Built, read only.** Every rule with its state and history. The site has no link to it, and it is closed on a site without accounts unless `MEDHODYA_REVIEW_DESK` is set. It holds nothing private: the same rules are in this public repository |
| GET `/knowledge/search`, `/knowledge/sources/{id}`, `/knowledge/passages/{id}` | Public, limited | 8 | Cleared and approved only |
| POST `/admin/knowledge/ingestion`; POST `/admin/rules/{id}/review` | Staff role | 8 | Audited |
| POST, GET `/assistant/conversations`; GET, PATCH, DELETE `/assistant/conversations/{id}` | User | 9 | PATCH switches mode or profile |
| POST `/assistant/conversations/{id}/messages` | User | 9 | Server-sent events |

`/me`, `/me/export`, `/places`, `/doshas` and rule review are additions to the founder's list.

## Conventions
- **Errors:** `{"error": {"code": "birth_time_required", "message_key": "...", "details": {}}, "request_id": "..."}`. The web app translates `message_key`; the API sends no user-facing prose.
- **Another user's record returns 404**, not 403, so ids cannot be probed.
- **Not in Phase 1:** cursors and repeat keys below arrive with the first endpoints that need them.
- **Lists** use cursors: `?limit=&cursor=`.
- **Repeats:** POST accepts `Idempotency-Key`. Recalculating identical input returns the existing chart run.
- **Limits:** 429 with `Retry-After` when one network address asks too much (each endpoint has its number of calls a minute, and all share 120 seconds of computing an hour), 503 `busy` when all visitors together do, 413 for a request over 64 kB. Counted in memory by each running copy of the API.

## Example: calculate from a saved profile (later)
```json
POST /api/v1/charts/calculate
{"birth_profile_id": "uuid", "divisions": [1, 9, 10]}
```
```json
{"chart_run_id": "uuid",
 "conventions": {"version": "2026.1", "ayanamsa": "lahiri", "house_system": "whole_sign", "node_type": "mean"},
 "versions": {"engine": "...", "ephemeris": "DE440", "tzdb": "..."},
 "time": {"accuracy": "approximate", "uncertainty_minutes": 10, "utc_offset": "+05:30"},
 "planets": [{"planet": "moon", "sign": 4, "degree": 12.3456, "nakshatra": 8, "pada": 3, "retrograde": false, "near_boundary": false}],
 "warnings": [{"code": "ascendant_may_change", "affects": ["d9.ascendant", "d10.ascendant"]}]}
```
Values are illustrative, not a real chart.

## Example: assistant stream
Events in order: `status`, `sources`, `delta` (repeated), `final` or `error`. Chart facts are checked before `final`; if a check fails, the client replaces the streamed text with the corrected answer.
