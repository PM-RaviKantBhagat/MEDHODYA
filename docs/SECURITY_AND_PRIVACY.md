# Security and privacy

This is an engineering reading of the law, not legal advice. A lawyer should confirm the items marked **Lawyer** before launch.

## India's data protection law
The 2025 rules were notified in November 2025, and most duties start [eighteen months later](https://www.mondaq.com/india/data-protection/1775140/from-draft-to-reality-key-changes-in-indias-dpdp-rules-2025), in May 2027. We design for them now.

| Duty | Design |
|---|---|
| Clear consent notice | Separate consents by purpose, in the user's language, stored with the notice version |
| Access, correction, erasure | Export, edit and delete in Settings |
| Children: [verifiable parental consent, no tracking](https://dpdpa.com/dpdpa2023/chapter-2/section9.html) under 18 | Adults-only accounts in V1. **Lawyer:** may a parent save a child's birth details, and what proof is needed? |
| Breach notice | Contact list and written runbook before launch |
| Logs kept at least one year | **Lawyer:** how this fits with immediate account deletion. Our logs hold no birth data either way |
| Data outside India | Database and API in Mumbai. AI calls leave India, so only chart facts are sent and consent says so |

## Threats
| Threat | Control | Test |
|---|---|---|
| Reading another user's chart or chat | Service check, row-level security, same-owner foreign keys | Two-user test on every endpoint and table |
| Prompt injection from a user or a book | Books are quoted as data; tools take no user id; output validated | Attack set in CI |
| Runaway AI bills | Sign-in, per-user limit, monthly cut-off | Load test against a fake model |
| Leaked keys | Server-only variables, secret scan on each commit | CI |
| Login bypass | Checks sit in the API, never in Next.js middleware | Direct API calls without a token |
| Admin takeover | Staff roles in a private table, set by hand; two-step sign-in | Role tests |
| Bots | Per-address limits, challenge after unusual use | Rate tests |
| Vulnerable packages | Automatic update checks | CI |

## Retention (proposed)
| Data | Kept |
|---|---|
| Guest input | Not stored |
| Charts, reports, chats | Until the user deletes them |
| Inactive account | Deletion notice after 24 months |
| Audit events | 12 months, no birth data, hashed user id |
| AI usage | 12 months, then totals only |

Logs never contain birth details, message text or tokens.
