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

## What leaves the server
Only one outside service can be used, Google's Gemini, and only when a key is set and the person ticks a box. It gets a general question and passages from old books. Birth details, charts and earlier personal questions never go there. The filter for this can miss something typed by hand, and the page asks people not to type such details.

Chats and a connected chart stay in the page, or in the browser's storage after a separate yes. The server keeps neither.

## Threats
| Threat | Control | Test |
|---|---|---|
| Reading another user's chart or chat | Service check, row-level security, same-owner foreign keys | Two-user test on every endpoint and table |
| Prompt injection from a user or a book | The AI has no tools, sees no personal data and cannot change anything. Passages are passed as data, and each paragraph is checked before it is shown | `tests/api/test_chat.py` |
| Runaway AI bills | Sign-in, per-user limit, monthly cut-off | Load test against a fake model |
| Leaked keys | Server-only variables, secret scan on each commit | CI |
| Login bypass | Checks sit in the API, never in Next.js middleware | Direct API calls without a token |
| An unapproved rule shown as a reading | One gate, `rules.shown()`; approval is tied to the exact words and to a named person | `tests/api/test_rules.py` |
| Admin takeover | Staff roles in a private table, set by hand; two-step sign-in | Role tests |
| Bots | Per-address limits, challenge after unusual use | Rate tests |
| Vulnerable packages | Weekly update pull requests | CI |
| Injected scripts | Content security policy limits where scripts load from and where data can go. It still allows inline scripts, which Next.js needs on static pages; tighten in Phase 10 | Header check |
| Stolen open browser | Deleting an account needs the password again | API and browser tests |

## Retention (proposed)
| Data | Kept |
|---|---|
| Guest input | Not stored |
| Charts, reports, chats | Until the user deletes them |
| Inactive account | Deletion notice after 24 months |
| Audit events | 12 months, no birth data, hashed user id |
| AI usage | 12 months, then totals only |

Our logs never contain birth details, message text, tokens, ids or email addresses; a test checks this. Supabase Auth keeps its own service logs, which can hold email and network addresses. The privacy notice says so.

## Known limits
- A sign-in token stays valid for up to an hour after sign-out or account deletion. After deletion it reads nothing, because the account is gone.
- The terms and privacy notice are drafts written by the developer. **Lawyer:** review before launch.
- Limits cover every public endpoint: calls a minute and computing time an hour for each address, and computing time a minute and a day for everyone together. They count in the memory of each running copy of the API. A request over 64 kB is refused unread. Supabase limits sign-in attempts. Many people on one mobile network can share an address, so the limits are loose. Behind a host's proxy the API must be told which proxy to trust: see the deployment guide.
