# Development roadmap

A phase ends when its acceptance criteria pass and the founder has seen it. Critical test failures stop the next phase.

| Phase | Delivers | Accepted when | Needs from the founder |
|---|---|---|---|
| 0 | This blueprint | Founder approves | Decisions |
| 1 | Foundation | Criteria below | Approval |
| 2 | Birth profiles, places, historical time, planet positions | Astronomy and time tests pass; unknown time handled | |
| 3 | D1, D9, D10, houses, Nakshatras, North and South Indian chart drawings | Boundary tests pass; journey A works in both languages | Chart style preference |
| 4 | Vimshottari, Yogas, Doshas, rule engine | Every rule shown has a source and reviewer | **A named Jyotish reviewer** |
| 5 | Ashtakoota, Manglik | Full Nakshatra pair table passes | Which tradition is the default |
| 6 | Career analysis | Every finding cites a passage | |
| 7 | Panchang, then Muhurat | Almanac comparison explained | Regional tradition |
| 8 | Book ingestion, review desk, library search | First 5 books cleared, proofread and searchable | Rights decisions |
| 9 | Companion | Assistant test set passes; budget cut-off works | AI budget |
| 10 | Launch readiness | Security, load, accessibility and backup restore tests pass | Launch approval |

**Suggested change:** begin the Phase 8 review desk and the first three books alongside Phase 4. Phases 4 to 6 cannot show cited rules without them.

## Engine progress
At the founder's request on 25 December 2026 the calculation parts of Phases 2 and 3 were built first: birth time, planet positions, Lagna, houses, Nakshatra, Pada, D1, D9 and D10. Birthplace search, the birth details form, the chart drawings and the Kundli page followed the same day. Vimshottari Dasha (Phase 4) came next, after the founder approved building every remaining feature. The Panchang page (Phase 7) followed, then Ashtakoota marriage matching (Phase 5) without Manglik, and Muhurat (Phase 7) for eight occasions without the rising sign. The Library search (Phase 8) and a Companion without AI (Phase 9) came next; the review desk, cleared rights and an AI service are still open in both phases. Not yet built from Phases 2 and 3: saved birth profiles and saved charts.

## Phase 1 scope
Approved by the founder on 25 December 2026. Built; waiting for the founder's review.

Included: repository and layout, documents, web shell in Hindi and English with navigation and design tokens, sign-up, sign-in, sign-out, password reset, language setting, consent records, data export, account deletion, the full schema as migrations, API skeleton with health and `/me`, structured logs, automated checks on each change, container file and deployment guide.

Not included: any chart, prediction, AI answer or public launch. Those pages say "not available yet".

Acceptance criteria:
1. One documented command starts everything on a clean machine.
2. A user can register, confirm by email, sign in, change language, export data, delete the account and find nothing left behind.
3. Two-user tests pass on every table and endpoint on a real Supabase stack.
4. No interface text is hardcoded; a check fails the build if Hindi or English is missing a string.
5. The engine package cannot import API, database or AI code.
6. Secret scan, type checks, tests and accessibility checks run on every pull request.
7. No paid service is started. A hosted preview waits for the founder's account decision.
