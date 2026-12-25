# AI Jyotish Companion

## Built so far: a Companion without AI
The founder asked for no running cost, so the Companion at `/features/companion` uses no AI model and no outside service. It is open to guests.

1. The question is read with the Library's glossary, in Hindi, English or Hindi typed in English letters.
2. If it fits one of the answers in [`answers.toml`](../apps/api/medhodya/data/answers.toml), that answer is shown. The answers were written ahead of time in both languages, each from quoted pages that were compared with the page image.
3. Otherwise the closest passages of the Library are shown as printed, with a note that there is no ready answer.
4. Questions about the asker's own chart, future, marriage or work are answered with what cannot be known, and a birth form is offered below. It shows which places in that chart Brihat Jataka speaks of, matched by the engine (`POST /readings`). What the book says stays hidden until a Jyotishi approves the rules. Questions about health, death, children and money get no such form, and signs of distress bring the Tele-MANAS helpline, 14416.

The Companion itself never states a planetary position, Dasha, score or time. They come from the engine. Questions are not stored or logged. The answers are marked as not reviewed until a Jyotishi approves them. [`companion_questions.py`](../tests/api/companion_questions.py) holds about 250 test questions with the answer each must get. They were used to tune the matching, so real questions will be missed more often than these.

To add an answer: add it to `answers.toml` with its quotes and to the test questions. The tests check that each quote stands on the page named.

Everything below is the design for an AI service, if one is added later. It would take the place of step 3 and keep the same page.

## One answer, step by step
1. Check sign-in, daily limit and consent for AI processing.
2. Classify intent and mode: general, personal, comparison or learning.
3. For a personal question, confirm the profile belongs to the user.
4. Fetch chart facts through tools: `get_chart_facts`, `get_dasha`, `get_rule_results`, `get_compatibility`, `get_panchang`, `search_passages`.
5. Build the context: fixed instructions, facts, passages with ids, conversation summary, recent messages, question.
6. Stream the answer.
7. Validate it. Repair once, or replace it with a safe answer.
8. Save the message, the chart runs it used and its citations.

Tools take no user id from the model. The server supplies the signed-in user, so a manipulated prompt cannot request someone else's chart.

## Validation
| Check | Method |
|---|---|
| Planet, sign, house, Nakshatra, degree, Dasha date, score | Extracted from the answer and compared with tool results |
| Citations | Must be ids retrieved for this answer. Title, page and verse are printed from our database, never from model text |
| Quotations | Must match the stored passage |
| Certainty, fear, death, illness | Rules plus a small classifier |
| Language | Must match the selected language |

If no approved passage supports a point, the answer says so. This lowers the risk of invented facts; it does not remove it, so the error rate is measured before launch.

## Privacy
The provider receives chart facts, not the name, birth date, time, place or email. Users can still type personal details into a question; the screen warns them. Only paid API tiers are used: [Gemini's free tier content is used to improve Google's products](https://aistudio.google.com/docs/pricing).

## Model choice
Not decided on price alone. A 200-question test in Hindi and English scores factual faithfulness, citation use, language quality and refusals. The adapter lets us change provider.

Estimated cost, assuming 6,000 input and 1,200 output tokens per answer and no caching discount. Hindi may use more tokens.

| Model | Input / output per million tokens | 20,000 answers a month |
|---|---|---|
| Claude Haiku 5.5 | $0.10 / $0.50 | $24 |
| [GPT-6 Luna](https://developers.openai.com/api/docs/pricing) | $0.10 / $0.50 | $24 |
| [Gemini 3.5 Flash-Lite](https://aistudio.google.com/docs/pricing) | $0.30 / $2.50 | $96 |
| Claude Sonnet 5.6 | $2.00 / $10.00 | $480 |
| [GPT-6.2 Sol](https://developers.openai.com/api/docs/pricing) | $2.00 / $10.00 | $480 |
| Claude Opus 5.6 | $4.00 / $20.00 | $960 |

20,000 answers is 1,000 active users asking 20 questions each. Claude prices are from Anthropic's price list as of 10 December 2026.

**Proposal:** test the first three plus Claude Sonnet 5.6 as the quality benchmark. Launch on the cheapest that passes. Set a daily limit per user and a hard monthly budget that switches the assistant to "back tomorrow" instead of overspending.

## Memory
| Kind | Kept | User control |
|---|---|---|
| Recent messages and summary | With the conversation | Delete conversation |
| Selected profile and language | With the conversation | Change any time |
| Saved preferences | Only when the user presses save | View, delete |

Nothing said in chat becomes a long-term memory by itself.

## Languages
Hindi and English are written and tested separately, not translated from each other. A glossary fixes Sanskrit terms, their Hindi and English forms and a short explanation. Users choose Devanagari or international numerals. A new language is added only with its own glossary, interface dictionary, reviewer and test set.

## Voice later
Input and output pass through `transcribe` and `speak` interfaces that ship empty. Text chat does not depend on them.
