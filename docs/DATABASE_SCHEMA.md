# Database schema

Full draft: [`design/schema_draft.sql`](design/schema_draft.sql): 21 tables for user data and content, 6 server-only tables, 29 foreign keys. It ran cleanly on PostgreSQL 16 with a stand-in for the vector type and for Supabase's sign-in tables. All 20 access, integrity and deletion checks passed (`evidence/schema_access_tests.sql`). Phase 1 reruns them on real Supabase.

```mermaid
erDiagram
  AUTH_USERS ||--|| PROFILES : "same id"
  PROFILES ||--o{ USER_CONSENTS : records
  PROFILES ||--o{ BIRTH_PROFILES : owns
  PROFILES ||--o{ AI_CONVERSATIONS : owns
  BIRTH_PROFILES ||--o{ CHART_RUNS : generates
  BIRTH_PROFILES |o--o{ AI_CONVERSATIONS : "selected / second"
  CHART_RUNS ||--|{ PLANETARY_POSITIONS : contains
  CHART_RUNS ||--o{ HOUSE_POSITIONS : contains
  CHART_RUNS ||--o{ DIVISIONAL_CHARTS : contains
  CHART_RUNS ||--o{ DASHA_PERIODS : contains
  DASHA_PERIODS |o--o{ DASHA_PERIODS : "parent of"
  CHART_RUNS ||--o{ RULE_EVALUATIONS : evaluates
  JYOTISH_RULES ||--o{ RULE_EVALUATIONS : "applied in"
  CHART_RUNS ||--o{ COMPATIBILITY_REPORTS : "side A / side B"
  COMPATIBILITY_REPORTS ||--|{ COMPATIBILITY_SCORES : "eight kootas"
  CHART_RUNS ||--o{ CAREER_REPORTS : generates
  AI_CONVERSATIONS ||--o{ AI_MESSAGES : contains
  AI_MESSAGES ||--o{ AI_CITATIONS : cites
  SOURCE_TEXTS ||--o{ SOURCE_PASSAGES : contains
  SOURCE_TEXTS ||--o{ INGESTION_JOBS : "processed by"
  SOURCE_PASSAGES ||--o{ PASSAGE_EMBEDDINGS : "indexed as"
  SOURCE_PASSAGES ||--o{ RULE_SOURCES : supports
  JYOTISH_RULES ||--|{ RULE_SOURCES : references
  SOURCE_PASSAGES ||--o{ AI_CITATIONS : "cited by"
```

## Where the diagrams and the written schema disagreed
| Topic | Found | Resolution |
|---|---|---|
| USERS table | In the illustrated ERD only | Dropped. Supabase already keeps logins; `profiles.id` is the same id |
| USER_SETTINGS | In the illustrated ERD only, as key and value | Typed columns and one `settings` field on `profiles`; consent gets its own table |
| Birth profile owner | USERS in one diagram, PROFILES in the other | `profiles` |
| `compatibility_scores` | In the written schema, missing from both diagrams | Added |
| `total_score` | In the illustrated ERD only | Not stored. Summed from the eight rows, so it cannot disagree with them |
| Passage to rule | Illustrated ERD also links them directly | Only through `rule_sources` |
| Comparison chats | Nowhere to hold the second person | `second_profile_id` added |
| Editing a birth profile | Would silently change what an old chart was based on | `chart_runs.input_snapshot` keeps the exact input |
| Rule versions | One row per rule | One row per version; only one approved version at a time |

## Who can see what
| Data | Signed-out | Owner | Other users | Reviewer |
|---|---|---|---|---|
| Birth profiles, charts, reports, chats | No | Yes | No | No |
| Approved passages from cleared books | Through the API | Yes | Yes | Yes |
| Unreviewed passages and candidate rules | No | No | No | Through admin API |
| Audit, usage, limits, staff roles | No | No | No | No (server only) |

Row-level security is on for every exposed table. Staff roles live in a private table, never in user-editable sign-in metadata. Two rows can only be linked if they share an owner; the database enforces that, not just the API.

## Deletion
| Action | Effect |
|---|---|
| Delete account | Profile, birth profiles, charts, reports, chats and citations are removed at once. Usage rows keep cost figures with no user |
| Delete birth profile | Its charts, reports and any chats about it are removed |
| Delete conversation | Messages and citations are removed |
| Retire a book or rule | Blocked while cited. Retrieval is switched off instead, so old answers keep their references |
| Backups | Deleted data ages out with Supabase's backup window (7 days on Pro) |

"Immutable" means a chart run is never edited. It can still be deleted by its owner, because the privacy right wins.

India's data rules also appear to require some logs to be kept for at least a year. See SECURITY_AND_PRIVACY.md.
