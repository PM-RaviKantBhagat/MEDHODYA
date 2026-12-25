# MEDHODYA Knowledge Intake — Book List

This is the controlled intake manifest generated from the user's **Book list.xlsx → Best books first** sheet.

## Non-negotiable gates

1. Workbook labels such as “Low risk”, “Probably fine”, or “Good OCR” are discovery metadata, not legal clearance or quality verification.
2. Every edition requires provenance and rights review before downloading, OCR, storage, retrieval, quoting, or commercial processing.
3. Preserve source edition, translator, language, page/chapter/verse, OCR confidence, and source checksum.
4. Candidate rules must retain exact passage citations and conflicting readings.
5. Only rules marked approved by the designated Jyotish reviewer, with rights-cleared source passages and regression tests, may affect production interpretations.
6. The initial production ruleset is Parashari-only. Jaimini, KP, Nadi, Lal Kitab and other systems remain isolated.
7. Vedas and astronomical Siddhanta texts are contextual/calendar/astronomy sources; do not treat them as natal prediction rulebooks without specific textual evidence.
8. This pipeline grounds runtime retrieval and deterministic rule evaluation; it does not retrain foundation-model weights.

## Intake states

`unverified → rights_review → rights_cleared → ingesting → proofreading → ready_for_review → approved_for_retrieval`

Any unresolved rights, OCR, attribution, translation, or reviewer issue blocks production use.

## Manifest

See `source_intake_manifest.json` for the first 19 priority records transcribed from the workbook. The workbook contains 63 shortlisted titles overall; the remaining 44 still require staged classification. All manifest entries begin as unverified and not ingested.