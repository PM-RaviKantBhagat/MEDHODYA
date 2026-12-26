# AI engine: audit and what was built

25 December 2026, for the founder's master build prompt. It covers the branch `ai-engine`, which starts from `private-test-link`. The earlier [PREDICTION_ENGINE_AUDIT.md](PREDICTION_ENGINE_AUDIT.md) looked at the repository before most features existed; where the two differ, this page is current.

**26 December 2026:** all 307 rules are active, on the founder's report that a Jyotishi approved them. [RULE_SOURCES.md](RULE_SOURCES.md) says what that record does and does not show. The tables below describe the day before.

## Found before the work

| Area | State found | What was done |
|---|---|---|
| Calculation engine | Working, tested against Swiss Ephemeris. One engine | Kept. No second engine was added |
| D2 to D60, transits | In the engine, on no page | Used in reports and in the Companion. D40 and D45 are still missing: the book's pages are unreadable |
| Library search | By word only | Search by meaning added beside it, inside the API |
| Companion | One question at a time, no conversation, no chart in the answer | Rebuilt as a conversation. The written answers and the Library search are kept |
| Readings and rules | Hidden or shown together, by one switch | Each rule now has its own state, and is shown only when approved |
| Career and Yogas | Career's book chapter and the notes on Yogas were shown to users as "not reviewed" | Withheld until approved, as the founder decided |
| Reports | Career and Life Journey, positions and periods only | Reports on eight subjects added. The two old pages stay. Life Journey, Kundli and Career end with one long summary of the results above it: calculated facts and approved statements only, worded on the page from `apps/web/src/components/readings/summary.tsx`, no AI |
| Review of rules | Described in documents, nothing built | Reviewer's desk, record of decisions, script to apply them |
| Database tables for knowledge, rules and chats | In the migrations, used by no code | Left alone. There is no hosted MEDHODYA database |
| Career rule | In the engine twice: `career.py` and `readings.py` | Both kept. They read the same chapter for two pages |
| Tests | None for conversation, approval or consent | Added: see [TESTING_STRATEGY.md](TESTING_STRATEGY.md) |

## How an answer is made

```mermaid
flowchart LR
  Q[Question] --> S{Danger, or a subject<br/>never read from a chart?}
  S -->|yes| H[Helpline, or the limit is explained]
  S -->|no| P{About the person's own chart?}
  P -->|yes, chart connected| E[Engine: chart, Dasha, transits]
  E --> R[Approved rules only]
  R --> T[Report: what was found, for and against, limits]
  P -->|yes, no chart| C[Asks for the chart]
  P -->|no| W[Answer written ahead of time]
  W -->|none fits| L[Library search by word and meaning]
  L -->|person allowed it, nothing personal in it| G[Gemini words the passages, each paragraph is checked]
  L -->|otherwise, or if anything fails| X[The passages as printed]
```

No AI has been trained. The books are searched, and the rules were drafted from their pages for a person to approve.

## Against the ten phases

| Phase | State |
|---|---|
| 1 Audit | Done, this page |
| 2 Engine | Done, except D40 and D45 |
| 3 Retrieval | Done for the 20 books, in files inside the API. Not built: uploading a PDF on the site, background jobs, pgvector. They need a database |
| 4 Rules | The way from candidate to active works and is tested. **No rule is approved** |
| 5 Companion | Done. Conversations stay on the person's device |
| 6 Reports | Done as observations. Interpretation waits for approved rules |
| 7 Review desk | Reading, trying a birth, deciding and downloading decisions work. A developer applies the file. Not built: sign-in for reviewers |
| 8 Evaluation | The script works. No case records exist, so nothing about real lives is measured |

## Known limits
- **Search is modest.** The right page is among the first eight for 57% of 187 test questions (51% by word alone). The gain comes mostly from giving rare words more weight. See [EVALUATION.md](EVALUATION.md).
- **The check on Gemini's words** compares quotations, page numbers, planets, signs, houses and unusual words with the passages. It cannot tell whether a sentence has the right meaning. Each such answer says that an AI worded it.
- **The filter that keeps personal details from Gemini** is a set of patterns. It holds back more than it must and can still miss something.
- **Gemini has never been called from this code.** No key exists yet. The tests use a stand-in.
- **Chats on the device** are readable by anyone who uses that browser, and do not follow the person to another device.
- **Limits per address and the daily AI limit** are counted in each running copy of the API.
- The Hindi has not been checked by an independent reader, nor the privacy text by a lawyer.

## Waiting for people
1. The Jyotishi: confirm the exact wording on the sheet of all rules.
2. The Jyotishi: the open questions for the reviewer in RULE_SOURCES.md.
3. A cleared edition of Brihat Parashara Hora Shastra, for Parashari rules on people's lives.
4. Optional: `GEMINI_API_KEY`.
5. Optional: a hosted database, for accounts, chats across devices and reviewer sign-in.
