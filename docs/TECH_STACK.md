# Technology choices

Checked 25 December 2026. Prices are list prices in US dollars before tax. Pages marked † came from a stored copy up to two months old; recheck before paying.

| Part | Choice | Why |
|---|---|---|
| Web | Next.js 16.5.2 or later, TypeScript, Tailwind | 16.x is the [active long-term line](https://nextjs.org/support-policy); 16.5.2 carries the [December security fixes](https://nextjs.org/blog/december-2026-security-release) |
| Translation | next-intl message dictionaries with ICU formatting | Plurals, dates and numerals per locale |
| API | Python 3.13, FastAPI, Pydantic | Typed requests; the API schema is generated from code |
| Database and sign-in | Supabase in Mumbai (`ap-south-1`) | Same region as the founder's existing projects; Postgres 17, row-level security, pgvector |
| Web hosting | Vercel | Fits Next.js; the founder already has an account |
| API hosting | Google Cloud Run, Mumbai | [Tier 1 pricing, monthly free allowance](https://cloud.google.com/run/pricing)†; runs a normal container, so it can move |
| Astronomy | Skyfield 1.55 with JPL DE440 | See below |
| Birthplaces | GeoNames, a file inside the API, made by `scripts/build_places.py` | [Attribution licence, commercial use allowed](http://www.geonames.org/export/); no birthplace leaves our servers. Every town in India above 1,000 people and elsewhere above 15,000 |
| Typeface | Anek Devanagari, one variable font for Hindi and English, served from our own site | [SIL Open Font License](https://github.com/EkType/Anek) |
| Pictures of planets, sky and instruments | Drawn in code in `apps/web/src/components/sky/` | Our own. The sky's colour uses a rough Sun height; every position shown comes from the engine |
| Timezones | IANA database, pinned version | Handles India's wartime clock changes |

## Ephemeris licensing
| Option | Cost | Obligation | Verdict |
|---|---|---|---|
| **Skyfield + DE440** | Free | Keep the MIT notices | **Recommended** |
| Swiss Ephemeris, AGPL | Free | The [whole software project](https://www.astro.com/swisseph/swephinfo_e.htm) must be AGPL or compatible, chosen before a public service starts. Being free of charge is not an exemption the page offers | Only if you want MEDHODYA to be open source for good |
| Swiss Ephemeris, professional | CHF 700, six years, unlimited projects | Signed contract, renewal | Fallback |
| `libephemeris` | Free | AGPL-3.0, same issue | Rejected |

### Does the free option work?
Yes, on a first check. 300 random moments from 1920 to 2026 at Indian latitudes, compared with Swiss Ephemeris (`docs/evidence/ephemeris_check.py`):

| Body | Largest difference, arcseconds |
|---|---|
| Moon | 2.14 |
| Mars | 0.86 |
| Jupiter | 0.71 |
| Saturn | 0.56 |
| Venus | 0.49 |
| Mercury | 0.25 |
| Sun | 0.19 |
| Ascendant | 0.17 |
| Mean node (Rahu) | 0.13 |

None of 2,100 planet positions landed in a different sign or Navamsa/Pada. For scale, one Pada is 12,000 arcseconds. **Limits:** Swiss Ephemeris ran in its built-in lower-precision mode, and this is one comparison, not validation. The engine has since been compared with the full files; see TESTING_STRATEGY.md. Swiss Ephemeris is used only as a developer-side comparison and is not shipped; the CI import rule blocks it.

## Accounts today
- Supabase: free plan, already at its limit of [two active projects](https://supabase.com/pricing.md) (`splitsquad`, `plateup`). A third needs Pro or pausing one.
- Vercel: Hobby. Users in Vercel's forum quote its rule as "non-commercial personal use". I could not find Vercel's own definition, so ask Vercel before a public launch on Hobby. Hobby projects [can be paused](https://vercel.com/docs/limits/fair-use-guidelines) when they pass the limits.
- GitHub: `PM-RaviKantBhagat/MEDHODYA` is public by the founder's decision, with no licence chosen yet. Until one is chosen, others may read the code but have no permission to reuse it.

## Running cost
| Stage | Fixed cost a month | Notes |
|---|---|---|
| Phase 1 and development | $0 | Local database, GitHub checks, no hosted services |
| Public launch | about $45 | [Supabase Pro $25](https://supabase.com/pricing.md) (daily backups, no pausing) and [Vercel Pro $20](https://vercel.com/pricing). Cloud Run should start inside its free allowance, but needs a billing account |
| AI answers | see AI_ASSISTANT_DESIGN.md | Grows with use; capped by us |
