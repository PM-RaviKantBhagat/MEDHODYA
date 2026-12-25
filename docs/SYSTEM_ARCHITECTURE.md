# System architecture

## Shape
One web app, one API, one database. The API is a modular monolith: separate modules in one deployable service. Nothing yet justifies the cost of running several services.

```mermaid
flowchart TB
  U[Browser, Hindi or English] --> W[Next.js web app]
  W -->|sign-in| A[Supabase Auth]
  W -->|REST and streaming, user token| API
  subgraph API[FastAPI service]
    direction TB
    R[Routes: validation, auth, rate limits] --> S[Services: ownership checks, transactions]
    S --> E[Jyotish engine: pure Python, no network, no database, no AI]
    S --> K[Knowledge retrieval: approved and cleared passages only]
    S --> O[AI orchestrator]
    O -->|reads results through tools| S
    O --> V[Answer validator]
  end
  O --> M[AI model provider adapter]
  S --> D[(PostgreSQL: data, row-level security, pgvector)]
  J[Ingestion worker, run on demand] --> D
  J --> F[(Private file storage: book scans)]
```

The Library, reports and Companion do not use the database or the worker. The API reads files that ship inside it (`apps/api/medhodya/data/`): the books with their word vectors, written answers, rules and the record of reviews. An AI provider is optional. How an answer is made today: [AI_ENGINE_IMPLEMENTATION_AUDIT.md](AI_ENGINE_IMPLEMENTATION_AUDIT.md).

## Rules the code must obey
1. `engine/` imports nothing from the API, database or AI packages. A CI import check fails the build otherwise.
2. The AI never supplies a chart fact. It receives results from tools, and the validator compares every planet, sign, house, Nakshatra, date and score in its answer with those results.
3. The web app talks to Supabase only for sign-in. All data goes through the API, so there is one place for rules.
4. The API verifies the user's token against Supabase's published public keys, then runs user reads inside a transaction as the `authenticated` database role, so row-level security still applies if API code has a bug.
5. Account deletion runs as a database function that acts only on the signed-in user. The API holds no Supabase secret key.
6. Results are written by a separate server role, after an explicit ownership check.
7. Every calculation is a function of input, engine version, convention version, ephemeris file and timezone version. Same inputs give the same `input_hash` and the same result.

## Repository layout
```
apps/web/            Next.js app; messages/hi.json, messages/en.json
apps/api/medhodya/   routes/ services/ knowledge/ rules/ predict/ ai/ data/
packages/engine/     birth, astronomy, zodiac, chart, dasha, panchang, matching, muhurat, yogas, career, ashtakavarga, shadbala, readings, vargas, transits; conventions/ holds versioned settings. Later: rules
supabase/migrations/ numbered SQL
tests/               golden/ engine/ api/ security/ assistant/ e2e/
docs/
```

## The 19 backend modules
| Where | Modules from the specification |
|---|---|
| `routes` and `services` | Authentication, user profiles, birth profiles, conversation history, audit and monitoring |
| `engine` | Location and timezone maths, astronomy, chart calculation, divisional charts, Dasha, rules, compatibility, career, Panchang, Muhurat |
| `knowledge` | Ingestion, retrieval, citation management |
| `assistant` | AI conversation |

## Decision records
| # | Decision | Alternatives rejected | Reverse later? |
|---|---|---|---|
| 1 | Modular monolith | Microservices: more cost and failure points, no benefit at this size | Yes |
| 2 | Python engine and API | TypeScript engine: weaker astronomy libraries | Costly |
| 3 | Skyfield with JPL DE440 | Swiss Ephemeris: AGPL or CHF 700. See TECH_STACK.md | Yes, behind an adapter |
| 4 | API in front of the database | Browser straight to Supabase: rules spread over two places | Costly |
| 5 | Supabase for Postgres and sign-in | Own auth: avoidable security risk | Medium |
| 6 | Provider-neutral AI adapter | One vendor's SDK everywhere | Yes |
| 7 | Guests are not stored | Anonymous accounts: personal data with no owner to ask | Yes |
| 8 | Sign-in session kept in browser storage; pages with personal data load it from the API | Session cookies: the site renders no personal data on the server, so they would add code without a benefit yet | Yes |
| 9 | Books, vectors and reviews as files in the API; chats on the device | Hosted Postgres with pgvector: no MEDHODYA database exists, and the free plan is full | Yes |
