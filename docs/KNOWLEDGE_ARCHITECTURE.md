# Knowledge architecture

Principle: a book in the folder is not knowledge. A passage becomes usable only after rights, edition, text and page have been checked, and a rule only after a person approves it.

## What we hold
| Set | Contents | State |
|---|---|---|
| Downloaded books | 57 titles, scans and machine-read text | Rated low risk or "probably fine"; not legally cleared |
| GRETIL Sanskrit texts | 102 typed files | CC BY-NC-SA 4.0: credit, non-commercial, share adaptations alike |
| Catalogue | 13,323 Archive.org links | 8,218 need a copyright check. Excluded |
| Founder's "approximately 56 books" | Unknown | **Open question:** the 57 above, or a separate set? |

## Coverage for the first rules
| Need | Best source held | Gap |
|---|---|---|
| General natal rules | Brihat Jataka (1885 English; typed Sanskrit) | Good starting point |
| Career | Brihat Jataka, Chapter X, on avocation | One text only |
| Compatibility | Muhurta Chintamani | Hindi and Sanskrit scan with rough machine text; page-by-page proofreading |
| Vimshottari results | Jataka Chandrika | Machine text rated unusable; OCR must be redone |
| Parashari core | None | **No openly licensed English Brihat Parashara Hora Shastra found.** License one, commission one, or work from a cleared Sanskrit edition |
| Panchang | Surya Siddhanta, Indian Calendar, Indian Chronology | Good |

Most of the 57 are Vedas, Puranas and astronomy. They suit the learning section but supply few birth-chart rules.

Even the best machine text needs proofreading. The catalogue rates this Brihat Jataka scan "Good", yet Chapter X, verse 1 reads "A poison gots wealth from Lis fatliori", evidently "A person gets wealth from his father".

## Pipeline
```mermaid
flowchart LR
  A[Register book and edition] --> B{Rights check}
  B -->|unclear or restricted| X[Kept private, never retrieved]
  B -->|cleared| C[Extract text or OCR]
  C --> D[Proofread against page image]
  D --> E[Split by verse or section]
  E --> F[Passage approved]
  F --> G[Search index and embeddings]
  F --> H[AI proposes candidate rules]
  H --> I{Human reviewer}
  I -->|approve| J[Versioned rule]
  I -->|reject| K[Kept with reason]
```
Approving a rule requires a reviewer, a date and at least one linked passage. The database blocks an approved rule without a review date, blocks edits to approved rules, and blocks retrieval from any book whose rights are unclear. The service checks the linked passage.

## Rights
Four separate permissions are stored: retrieve, quote, redistribute and commercial processing. GRETIL material is tagged so it can be switched off in one step if MEDHODYA ever earns money. Excluded without written permission: sanskritdocuments.org, Vedic Heritage Portal, IGNOU course books. Uploader "public domain" labels are not evidence.

## Retrieval
Search by keyword and by meaning together, filtered by category and tradition, returning passages with their page references. **BGE-M3** is the first embedding model to test: it scored highest among existing multilingual models on a [Hindi retrieval benchmark](https://arxiv.org/html/2409.05401v3) (46.2 against 44.4 for mE5-Large). That benchmark does not cover Sanskrit verse, so Phase 8 decides on our own 100-question test in Hindi, English and transliterated Sanskrit. Its licence and hosting cost are also confirmed then.

Sanskrit is stored in Devanagari and IAST so "Nakshatra", "नक्षत्र" and "nakṣatra" find the same passages.
