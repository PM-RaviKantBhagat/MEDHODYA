# Jyotisha corpus research and acquisition plan

**Status:** research register, not an approved prediction corpus  
**Branch:** `private-test-link`  
**Scope:** Parashari-first natal Jyotisha for career, personal life and family timelines  
**Policy:** source text is not a prediction rule; an extracted rule is not usable until an expert approves it.

## Executive decision

Build the corpus around classical **Jyotisha / Hora** works, not by indiscriminately ingesting every Veda or Hindu scripture. The Vedas, Vedangas, Upanishads, Itihasas and Puranas are important for historical, philosophical, ritual and astronomical context, but they are not interchangeable with the later horoscopic rule corpus needed for D1/D9/D10, Bhava, Dasha and Gochar interpretation.

The initial Parashari-first sequence is:

1. Brihat Parashara Hora Shastra (BPHS): core source for grahas, rashis, bhavas, vargas, yogas, strengths, Dashas, Ashtakavarga and house results. Compare editions; the extant text has variant chapter/verse arrangements.
2. Phaladeepika: corroborating classical Hora material, including house and planetary results, yogas and Dashas.
3. Saravali: detailed planetary, house, strength and combination material.
4. Brihat Jataka: an important earlier Hora text; useful as a parallel tradition, not silently treated as identical to BPHS.
5. Jataka Parijata: later synthesis and corroboration.
6. Hora Sara and Uttara Kalamrita: supplementary sources; keep lineage and edition metadata.
7. Topic-specific works only after core coverage: Dasha, transit, Ashtakavarga, Prashna, Muhurta, marriage and other specialized domains.

Jaimini, Tajika/Varshaphala, Nadi, Lal Kitab and KP should be separate optional traditions, not mixed into a Parashari ruleset by default.

## Acquisition register

The rights label applies to the *specific digital edition or transcription*, not merely to the ancient underlying work. A public-domain Sanskrit work can still be represented by a copyrighted modern translation, edited text, scan, OCR transcription or database.

| Source | What it offers | Access and format | Rights / MEDHODYA decision |
|---|---|---|---|
| Sanskrit Wikisource — BPHS | Sanskrit text, chapter structure, searchable pages; includes chapters on vargas, houses, Dashas, Antardashas and Ashtakavarga | [BPHS index](https://sa.wikisource.org/wiki/बृहत्पाराशरहोराशास्त्रम्); page-level text and export formats | Wikisource page contributions are CC BY-SA; preserve attribution and share-alike obligations for adapted text. Verify the exact page/revision licence before copying into a commercial product. Candidate for a controlled Sanskrit-text pilot, not yet expert-verified. |
| GRETIL | Broad machine-readable Sanskrit corpus, including Vedic and Shastra texts | [GRETIL](https://gretil.sub.uni-goettingen.de/); UTF-8/TEI and legacy downloads | GRETIL explicitly says its files are for scholarly reference and commercial use is excluded; its files also retain original rights. **Do not ingest into commercial MEDHODYA** without written permission and per-file rights clearance. |
| Muktabodha Digital Library | 3,000+ preserved Sanskrit texts; searchable e-texts, manuscript images and Vedic collections | [Digital Library](https://muktabodha.org/digital-library/) and [legacy catalogue](https://muktalib7.com/DL_CATALOG_ROOT/digital_library.htm) | E-texts are CC BY-NC 4.0 unless otherwise noted; NC is incompatible with commercial processing. Private study only unless permission is obtained. |
| Jyotish Rahasya downloads | Multiple BPHS translations/editions listed | [Download catalogue](https://jyotishrahasya.org/download/) | The page lists downloads but does not establish redistribution or AI-processing rights. Do not ingest until edition-level rights are confirmed. |
| Internet Archive scans | Historical printed editions and scans of Hora works | Search/catalogue by exact title and edition | Item-level rights statements vary and uploader metadata is not conclusive. Use for bibliographic discovery; download only after verifying the scan's edition, publication details and rights. |
| Sanskrit Wikisource | Other Sanskrit scriptures and Shastra texts | [Sanskrit Wikisource](https://sa.wikisource.org/) | Page markup is generally CC BY-SA; verify every page and source edition. Use only where relevant, with attribution/share-alike compliance. |
| Digital Corpus of Sanskrit | Searchable Sanskrit corpus and linguistic data | [DCS](https://www.sanskrit-lexicon.uni-koeln.de/scans/csldoc/) | Treat each dataset's stated licence separately. Useful for language support and philology, not a source of astrological predictive rules. |
| Sanskrit dictionaries / lexical resources | Sanskrit-to-English lexical lookup and morphology | [Cologne Sanskrit Lexicon](https://www.sanskrit-lexicon.uni-koeln.de/) | Check individual data-set terms before bundling. Use for Sanskrit terminology, not as an authority for Jyotish interpretation. |

### Explicit exclusions until rights are cleared

- GRETIL files with non-commercial / scholarly-only restrictions.
- Muktabodha CC BY-NC material.
- Modern English/Hindi translations and commentaries with unknown or active copyright.
- PDFs uploaded to random repositories or GitHub without a credible licence statement.
- Any edition where the page images, text, translator, publisher or provenance cannot be established.

Do not infer that a work is open-licensed because its underlying composition is ancient.

## What the Vedas and related literature are for

| Corpus | MEDHODYA use | Not to be used as |
|---|---|---|
| Four Vedas (Samhita) | Historical and cultural context; Vedic vocabulary and references | A substitute for a systematic natal-Hora ruleset |
| Vedangas, especially Jyotisha Vedanga | Calendar, calendrics, timekeeping and the historical development of Jyotisha | A direct source for modern D1/D9/D10 career predictions |
| Siddhanta astronomy (e.g. Surya Siddhanta, Aryabhatiya, Brahmasphutasiddhanta) | History and comparison of astronomical models and calendrical methods | A substitute for ephemeris calculations unless a specific model is intentionally implemented and benchmarked |
| Upanishads, Itihasas and Puranas | Philosophical, narrative and cultural context; carefully sourced references | Evidence for a specific natal-chart prediction unless a cited Jyotisha rule explicitly uses the passage |
| Smriti / Dharma literature | Historical social context for terms and practices | Modern normative advice or deterministic prediction |

Keep a separate **scriptural/context library** and **technical Jyotisha rules corpus** so retrieval does not blend them.

## Knowledge domains to cover

### Core chart grammar
- Graha nature, dignity, rulership, aspects, conjunctions, combustion, retrogression and avasthas.
- Rashi, nakshatra, pada, bhava, bhavesha, karaka and functional benefic/malefic rules.
- Shadbala, Ishta/Kashta and other strength measures, only with a documented calculation convention.
- Bhava interpretation and house-lord placement, including exceptions and competing rules.

### Vargas
- D1 as the natal foundation.
- D9/Navamsha: exact classical scope and how it modifies judgement; avoid treating it as a generic second chart.
- D10/Dashamsha: profession and karma-related interpretation.
- D7/Saptamsha: children; D12/Dwadashamsha: parents/lineage; D4/Chaturthamsha: property/fortune; other vargas only where the chosen text supports their use.
- Preserve source-specific disagreement about varga assignment and interpretation.

### Timing
- Vimshottari Mahadasha, Antardasha and Pratyantardasha, Dasha balance and sequence.
- Other Dasha systems only as separately named systems with applicability conditions.
- Gochar/transits, especially Saturn/Jupiter/nodes, with explicit reference frame (natal Moon, Lagna, or another rule-defined reference).
- Ashtakavarga and Bhinna/Sarva Ashtakavarga where source-supported.
- Annual charts/Tajika only in a separate tradition module, never silently mixed into Parashari.

### Life domains
- Career: 2nd, 6th, 10th, 11th; D10; relevant karakas, strengths, yogas, Dashas and transits.
- Personal life: Lagna, Moon, relevant houses and source-approved combinations.
- Marriage/partnership: 7th, relevant karakas, D9 and timing rules.
- Family/parents: 2nd, 4th, 9th, 12th and D12 where applicable.
- Children: 5th and D7 where applicable.
- Education: 4th, 5th, 9th and relevant vargas.
- Property: 4th and D4.
- Health-related traditional interpretations require a special safety review; never present them as medical diagnosis or advice.

## Rule extraction contract

Every candidate rule must be stored as structured data, not just embedded prose:

- stable rule code and version;
- tradition and named source edition;
- chapter, verse, page and exact passage;
- original Sanskrit and transliteration where available;
- translation and translator attribution;
- chart conditions (D1/D9/D10 etc.), reference frame and required calculations;
- interpretation, scope, exceptions and contraindications;
- source quality and OCR/proofreading state;
- whether the rule is corroborated, contradicted or unique;
- reviewer decision, reviewer identity, date and rationale;
- effective version and deprecation history.

A candidate rule must not become active just because an LLM extracted it. The LLM may suggest a structured rule and link evidence; a qualified reviewer approves or rejects it.

## Historical validation data

Collect consented, anonymized cases with:
- birth date, local birth time, birthplace, timezone and provenance of time;
- birth-time uncertainty and sensitivity runs;
- event type, independently verifiable date/range and evidence quality;
- events that happened and events that did not happen;
- no retrospective rewriting of the prediction after seeing the outcome.

Separate the expert's interpretation from the observed event label. Use blinded review, holdout cases, pre-registered evaluation criteria and a record of failed predictions. Historical fit is not proof that astrology predicts future events.

## Technical implementation rules

- The ephemeris/calculation engine remains deterministic and independent of the LLM.
- Store provider, endpoint, provider version, convention settings, request hash and response hash for each Navamsha call.
- Compare Navamsha results with MEDHODYA's independent Skyfield/JPL-based engine only after matching ayanamsa, node type, house system, timezone and time conventions.
- Never silently combine differing calculation conventions.
- Keep source passage retrieval separate from rule evaluation; every generated statement should point to one or more approved rules and exact source passages.
- The AI can explain approved rule results, describe uncertainty and ask for missing birth-time information. It must not invent calculations, citations or predictions.
- Do not output invented event probabilities or guarantee events. Confidence labels refer to the strength and consistency of textual support, not the probability an event will occur.

## Implementation sequence

1. **Rights and provenance register:** inventory the 57 already-recorded titles and the founder's separate PDF collection; reconcile duplicates and exact editions.
2. **Sanskrit BPHS pilot:** use only a rights-cleared source; compare the Wikisource Sanskrit text with at least one printed edition; proofread chapter/verse and page mapping.
3. **Parashari core:** add Phaladeepika, Saravali, Brihat Jataka and Jataka Parijata only after edition-level rights checks.
4. **Domain packs:** Dasha, D9/D10, transits, Ashtakavarga, career, marriage/family and other domains.
5. **Rule review console:** expert approve/reject with cited passage, reviewer, timestamp and version.
6. **Historical validation lab:** blinded cases, holdout sets, event labels and failure analysis.
7. **Controlled release:** only categories with adequate source coverage, approved rules and passing validation are enabled.

## Current repository facts / blockers

- Existing schema already models source texts, passages, embeddings, Jyotish rules and rule sources.
- Existing knowledge architecture notes 57 downloaded titles, 102 GRETIL text files and an Archive.org discovery catalogue; these are not all rights-cleared.
- No MEDHODYA Supabase project was identified in the connected account during the earlier audit. Do not apply migrations to another product's database.
- The founder's separate ~56 PDFs have not yet been reconciled with the 57-title repository inventory.
- The Jyotish reviewer is available, but reviewer identity/credentials and approval workflow access still need to be configured.
- This document is a research/acquisition plan. It does not assert that these texts have been downloaded, OCRed, reviewed or converted into approved rules.
