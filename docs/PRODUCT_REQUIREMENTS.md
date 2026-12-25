# Product requirements

Status: approved by the founder with the Phase 1 scope, 25 December 2026. Condenses the founder's master specification and records where this blueprint adds to or narrows it.

## Product
MEDHODYA is a free, India-first Vedic Jyotish platform in Hindi and English. It has no ads, donations or paid features (founder, 25 December 2026). It keeps three things visibly separate:

| Layer | What the user is told | How we prove it |
|---|---|---|
| Astronomy | Where the planets were | Tests against independent ephemerides |
| Tradition | What a named text or school says | Citation to a reviewed passage |
| Interpretation | What a reader might make of it | Labelled as traditional belief, not established by science |

## Users and journeys
| User | Journey | First available |
|---|---|---|
| Personal user | A. Create a birth chart | Phase 3 |
| Couple or family | B. Marriage compatibility | Phase 5 |
| Career-focused user | C. Career analysis | Phase 6 |
| Panchang user | F. Panchang and Muhurat | Phase 7 |
| Learner, enthusiast | D. General conversation, knowledge library | Phases 8 and 9 |
| Personal user | E. Conversation about own chart | Phase 9 |

## Requirements added by this blueprint
1. **Unknown birth time is a real mode.** No ascendant, houses, D9/D10 ascendant or exact Dasha dates are shown. Moon sign and Nakshatra appear only if they hold for the whole day; otherwise all candidates are listed.
2. **Approximate time shows what could change.** The engine recalculates at both ends of the stated range and marks every result that differs. A 5-minute shift changed the D9 ascendant in 39% and the D10 ascendant in 41% of 1,500 random charts (`docs/evidence/ephemeris_check.py`).
3. **Guests are not stored.** A guest can calculate a chart and see Panchang; the server saves nothing. The Library and today's Companion, which uses no AI, are open to guests too. Saving, and an AI Companion later, need an account.
4. **Adults only for accounts in V1.** See SECURITY_AND_PRIVACY.md. Whether an adult may save a child's birth details is a founder and lawyer decision.
5. **Someone else's birth details.** Compatibility involves a second person. The user confirms they have that person's permission.
6. **Unavailable means labelled.** Features not yet built are hidden or marked "not available yet", so nothing looks finished before it is.

## Content rules
No fear-based wording, no certainty, no paid remedies, no advice to make medical, legal, financial or marriage decisions on a chart alone. No prediction of death or illness. Dosha results always show the rule applied and known exceptions.

## Out of scope for V1
Voice, native mobile apps, languages beyond Hindi and English, Jaimini, Nadi and Prashna calculation, gemstone or remedy recommendations, social features, payments.

## Success measures
Calculation tests pass at the stated tolerances; every interpretation shown has a citation or a "no approved source" label; Hindi and English journeys both complete on a low-cost Android phone; no cross-user access in security tests.
