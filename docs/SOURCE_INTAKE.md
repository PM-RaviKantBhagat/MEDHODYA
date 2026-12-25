# Source intake — MEDHODYA Phase 1

## Purpose

Register classical Jyotish PDFs with reliable provenance before extracting passages or proposing rules. A PDF is an input artifact, not automatically a usable knowledge source.

## Required metadata

For each PDF, capture:
- Exact title and author/traditional attribution.
- Translator, editor, publisher, edition and publication year, where known.
- Language and script.
- Tradition and subject/category.
- Original filename, file size and SHA-256 checksum.
- How MEDHODYA obtained the copy.
- Rights evidence and separate permissions for retrieval, quotation, redistribution and commercial processing.
- Preferred citation form and any edition-specific page/verse conventions.

Unknown values remain explicitly unknown. Never infer public-domain status from an upload site or a seller's label.

## Rights gate

A source may move from `registered` to `rights_review` while evidence is collected. It may move to `rights_cleared` only after a named reviewer records evidence and a review timestamp.

The source may enter ingestion only when:
1. The rights status is compatible with the intended use.
2. The evidence is recorded.
3. A rights review timestamp exists.
4. The required permission flags are explicitly set.

Permission dimensions are independent:
- `may_retrieve`: hosted systems may read the content.
- `may_display_quote`: passages may be shown to users, within applicable limits.
- `may_redistribute`: the source or its content may be redistributed.
- `commercial_processing_allowed`: content may be processed for a commercial service.

A non-commercial licence must not be treated as commercial permission. A purchased copy does not by itself grant redistribution or commercial-processing rights. When rights are unclear, keep the source private and out of retrieval.

## Processing stages

1. **Registered** — metadata and file checksum captured.
2. **Rights review** — evidence checked; no extraction for production retrieval.
3. **Rights cleared** — permitted processing scope recorded.
4. **Ingesting** — PDF text extraction or OCR; preserve original page numbers.
5. **Proofreading** — compare extracted text with page images, especially Sanskrit, verse numbers and tables.
6. **Ready for reviewer** — passages are verified and citations can be resolved.
7. **Rule review** — an expert reviews each proposed rule and linked passage.
8. **Approved** — only now may the rule be used in user-facing interpretation.

OCR confidence is a triage signal, not proof of correctness. Never silently repair an uncertain Sanskrit or translated passage.

## Classical source hierarchy

The first rule set is Parashari. Prioritize primary classical material and the reviewer's nominated editions. Keep direct verses, traditional commentaries and later practice clearly distinguished. Conflicting traditions or readings remain visible; do not collapse them into one rule.

## Rule approval requirements

Every approved rule must have:
- Stable rule code and version.
- Tradition, topic and applicability conditions.
- Plain-language interpretation in supported languages.
- At least one verified passage citation with chapter/section/verse/page as available.
- Evidence classification: direct verse, commentary or later practice.
- Reviewer identity, review timestamp and decision.
- Known variants, contradictions and limitations.

Approved rule versions are immutable. A correction creates a new version and preserves the old decision history.

## Data model

The existing `source_texts`, `source_passages`, `ingestion_jobs`, `jyotish_rules` and `rule_sources` tables remain the canonical knowledge model. Migration `20261225060900_source_intake.sql` adds intake status, rights evidence and an append-only `source_intake_events` audit table.

The migration is committed to the repository but must not be assumed applied to a live database until the MEDHODYA Supabase project is identified and the migration is run and verified there.

## First PDF batch

Start with 3–5 PDFs:
1. The reviewer-approved Brihat Parashara Hora Shastra edition.
2. Parashari career/profession references.
3. Dashamsha (D10).
4. Vimshottari Dasha.
5. Parashari transit principles.

Record the edition and rights basis for every file. Upload only the first batch initially so we can validate extraction quality and page citation fidelity before scaling to the full library.
