# AI Jyotish Companion

## Built so far
The Companion at `/features/companion` is a conversation, open to guests. It works in full without an AI service. Google's Gemini can word some answers if a key is set and the person allows it.

1. **Danger first.** Signs of distress bring the Tele-MANAS helpline, 14416. Death, illness, pregnancy, children and gambling are never read from a chart.
2. **Questions about one's own chart** go to the engine and the approved rules ([`predict/report.py`](../apps/api/medhodya/predict/report.py)). Without a connected chart, the Companion asks for one. The person must agree first. This path never uses an AI.
3. **Written answers.** A question that fits one of the answers in [`answers.toml`](../apps/api/medhodya/data/answers.toml) gets it. They were written ahead of time in both languages, from quoted pages that were compared with the page image.
4. **The Library**, by word and by meaning ([`retrieve.py`](../apps/api/medhodya/knowledge/retrieve.py)). The passages are shown as printed.
5. **Gemini, only after a yes.** It gets the general question and the passages from step 4, and nothing else. [`guard.py`](../apps/api/medhodya/ai/guard.py) holds back questions with names, dates, numbers, contact details or words such as "my". Each paragraph is checked before it is shown: it must name a passage, its quotations, planets, signs and houses must be in that passage, and it may not promise, frighten or give percentages. If a paragraph fails, it is dropped. If all fail, or the limit is reached, the passages are shown.

Answers from Gemini are kept in the API's memory, so that the same question does not use the limit twice. Written answers and book searches need no such memory.

**What the check cannot do:** it compares words, not meaning. A sentence can pass and still misread its passage. The page says that an AI worded it, and gives the sources.

**Memory.** A follow-up such as "and the next five years?" keeps the subject; the page sends the last few questions with it. Conversations and the chart live in the page. Two separate boxes keep them in the browser's storage. The person can rename, download, clear and delete conversations, and disconnect the chart. "What I know about you" lists what the person said apart from what the Companion took the talk to be about.

**Not stored or logged:** questions, answers and birth details. A rating logs the kind of answer and the choice.

Settings: `GEMINI_API_KEY`, `MEDHODYA_GEMINI_MODELS` (tried in order) and `MEDHODYA_AI_DAILY_LIMIT` (200 requests a day in each running copy). On the free tier Google may keep, read and use what it is sent, which is why nothing personal may go there.

The written answers are marked as not reviewed until a Jyotishi approves them. [`companion_questions.py`](../tests/api/companion_questions.py) holds about 250 test questions with the answer each must get. They were used to tune the matching, so real questions will be missed more often. To add an answer: add it to `answers.toml` with its quotes and to the test questions.

Everything below is the older design, for a paid AI service that also answers about a person's chart, with accounts and a database. None of it is built.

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
