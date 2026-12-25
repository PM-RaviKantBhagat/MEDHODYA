# Prediction engine repository audit

Audit date: 2026-12-25
Repository: PM-RaviKantBhagat/MEDHODYA
Working branch: private-test-link
Audited branch head: 1c93b73a27adc34ef322c760cac4d25fe40f1472

## Executive summary

MEDHODYA has a useful deterministic chart-calculation foundation and a career chart-observation endpoint. It does not yet have an operational career prediction pipeline. The next implementation should extend the existing application and knowledge schema rather than create a parallel product or rewrite the astronomy engine.

The approved product scope is:
- Hybrid deterministic Parashari Jyotish rules plus AI-assisted explanation.
- Lahiri ayanamsa and whole-sign houses, retaining the repository's versioned conventions and current node default.
- Five-year detailed career forecast and ten-year overview.
- Mandatory expert approval before a rule can affect a user-facing interpretation.
- Saved, versioned reports owned by authenticated users.
- Hindi and English.

## Confirmed existing foundation

### Calculation and API
- Python engine package: `packages/engine/medhodya_engine`.
- Existing chart calculation includes natal positions, D1/D9/D10, houses, Nakshatra/Pada and Vimshottari Dasha.
- Existing API birth input is defined in `apps/api/medhodya/routes/charts.py`; it supports exact, approximate and unknown birth-time accuracy, coordinates and IANA timezone.
- `apps/api/medhodya/routes/career.py` currently returns deterministic chart observations and explicitly reports `pending_expert_review`. It does not generate a career prediction.
- `apps/api/medhodya/main.py` already mounts the career router.
- Existing career frontend is `apps/web/src/components/career/career-analysis.tsx`.
- Existing frontend API helper exposes `api.career(birth)`.

### Persistence and security
- Migrations already define knowledge-related entities, chart runs, rule evaluations and career reports.
- `career_reports` currently references `chart_runs` and stores report JSON plus a ruleset version.
- RLS is enabled broadly; current policies grant authenticated users read access to their own career reports through chart-run ownership.
- The database design describes staff-only review and server-side writes. The implementation must preserve the existing API database-role and ownership model; do not grant browser clients direct publication rights.
- The roadmap says saved birth profiles and saved charts are not yet implemented. Do not assume their presence merely because related tables exist.

### Knowledge foundation
- `docs/KNOWLEDGE_ARCHITECTURE.md` describes a source ingestion and review pipeline, rights gating, passage proofreading, embeddings and rule approval.
- It records 57 downloaded titles, but says their rights are not legally cleared.
- It records GRETIL Sanskrit texts under CC BY-NC-SA 4.0, which is non-commercial and share-alike; these cannot automatically be treated as cleared for a commercial product.
- It identifies a major gap: no openly licensed English Brihat Parashara Hora Shastra was found in the existing corpus.
- It identifies Brihat Jataka Chapter X as a starting point for career material, but this is not a substitute for the founder's requested Parashari-first source hierarchy.
- `docs/RULE_SOURCES.md` explicitly says no Jyotish reviewer has approved the current rules.
- The knowledge architecture says the founder's approximately 56 books may be separate from the 57 titles already recorded. This needs reconciliation during intake.

## Gaps before a user-facing prediction can be produced

1. No career-specific approved Parashari rule set is currently evidenced.
2. The existing career endpoint returns observations only; no future career forecast.
3. Future transit and career-period orchestration are not implemented as a complete pipeline.
4. Knowledge ingestion/review infrastructure is described in docs and migrations, but must be checked module-by-module before relying on it.
5. Existing `career_reports` storage is not sufficient by itself to prove immutable, reproducible prediction-run provenance or report history.
6. Existing docs and implementation state are not fully synchronized: README still describes an earlier foundation-only state, while the branch contains additional features and the career endpoint.
7. The current branch is not protected. Work must remain on `private-test-link`; no changes to `main`.

## First implementation stage

Implement the source-intake and provenance foundation before attempting rule extraction:
- Reconcile the existing source catalogue with the founder's PDF collection.
- Add a source-intake register covering exact title, author, edition, language, file checksum, ownership/licence evidence and four separate permissions: retrieve, quote, redistribute and commercial processing.
- Keep unknown or restricted rights in a private, non-retrievable state.
- Add extraction/OCR job tracking and preserve page-level provenance.
- Keep source passages as candidate/unverified until proofread against page images.
- Do not embed or expose passages until the applicable rights and verification gates pass.
- Do not create or publish any Jyotish rule from a filename, catalogue record or unverified OCR text.

## Founder inputs received

- Source format: PDFs, to be uploaded from the founder's computer.
- Jyotish reviewer: available; identity and review scope still to be recorded.
- Source hierarchy: classical Parashari sources first.
- Development branch: `private-test-link`.

## Immediate dependency from the founder

Request the first 3–5 relevant PDFs, preferably covering:
- Brihat Parashara Hora Shastra or another primary Parashari source the reviewer considers authoritative.
- Dashamsha (D10) and professional indications.
- Vimshottari Dasha.
- Parashari transit principles.

For each file, ask for title, author/editor, edition/publication details and the founder's basis for use (owned copy, public domain, open licence, permission or unknown). A purchased physical or digital copy does not automatically grant redistribution or commercial-processing rights.

Also obtain the reviewer's name/credentials or relevant experience, languages, preferred editions and availability. The reviewer must independently approve rules; their approval should be recorded per rule version.

## Implementation guardrails

- Preserve the pure calculation engine boundary: no database, API, network or AI imports in `medhodya_engine`.
- No LLM-generated chart facts, dates or unverified citations.
- No unreviewed rule may influence user-facing interpretations.
- Preserve exact/approximate/unknown birth-time behavior.
- Keep reports reproducible and versioned; user deletion rights still apply.
- Do not claim predictive validity. Astrological predictions are traditional interpretations and are not scientifically established.
- Do not deploy a user-facing prediction feature until source, reviewer, calculation, security and output validation gates pass.

## Audit status

Repository inspection and architecture reconciliation: initial pass complete.
Source PDFs received: pending.
Reviewer identity and source permissions: pending.
Implementation of intake tooling: next engineering task.
