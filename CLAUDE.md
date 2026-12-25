# MEDHODYA: working rules

Free Vedic Jyotish platform, Hindi and English. Read `docs/SYSTEM_ARCHITECTURE.md` first. The founder, Ravi, approves each phase and every decision on cost, licensing, privacy, security or architecture.

## Never
- Let an AI model produce or change a planetary position, Dasha, score or Muhurat time.
- Fill a Jyotish table or rule from memory. It needs a cited passage and a human reviewer.
- Invent a citation, page, verse, test result or deployment URL.
- Import API, database or AI code into `packages/engine`.
- Ship Swiss Ephemeris or any AGPL package. It is a developer-side comparison only.
- Put birth data, message text or tokens in logs, fixtures or bug reports.
- Edit an approved rule or a finished chart run. Create a new version.

## Always
- Change a convention only in `data/conventions/`, with a new version number.
- Add every interface string to both `hi.json` and `en.json`.
- Add a two-user access test with each new table or endpoint.
- Mark unfinished features as unavailable.
- Update the matching document in the same pull request.
- Report failing tests plainly.

## Status
Phase 0. No application code exists. Commands will be listed here once Phase 1 creates them.
