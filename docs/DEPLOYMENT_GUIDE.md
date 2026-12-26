# Deployment guide

Status: the local setup works. Nothing is hosted.

| Environment | Web | API | Database | When |
|---|---|---|---|---|
| Local | Next.js dev server | Container | Supabase local stack | Phase 1 |
| Staging | Vercel preview | Cloud Run | Separate Supabase project | After the account decision |
| Production | Vercel | Cloud Run, Mumbai | Supabase Pro, Mumbai | Phase 10, founder approval |

## Accounts needed before staging
1. Supabase: upgrade to Pro, or pause an existing project. The free plan allows two active projects and both are in use.
2. Google Cloud: a billing account with a budget alert.
3. Vercel: confirm with Vercel whether Hobby suits a free public app, or use Pro.
4. An email sender for sign-up and password messages.
5. A domain name.

## Setting up a hosted environment
Not yet tried. Steps to follow once the accounts exist:

1. **Database.** `supabase link`, then `supabase db push`. Never run `supabase config push` or load `seed.sql`: both hold local-only values.
2. **API login.** Give it a long generated password: `alter role medhodya_api with password '...'`. Store it only in the API host's secret store.
3. **Sign-in settings** in the Supabase dashboard:
   - Email confirmation on; minimum password length 10; asymmetric (ES256) signing keys. The API refuses shared-secret tokens.
   - Site address, and allowed redirects for `/hi/auth/confirm` and `/en/auth/confirm` only.
   - Own email sender. Copy the two templates from `supabase/templates`.
   - Leave the default sign-in limits. The local file raises them for tests.
   - Turn the Data API off. The app does not use it, and the access rules hold even if it is on.
4. **API.** `docker build -f apps/api/Dockerfile -t medhodya-api .` from the project folder. Settings: `MEDHODYA_DATABASE_URL`, `MEDHODYA_SUPABASE_URL`, `MEDHODYA_WEB_ORIGINS`. Leave `MEDHODYA_SHOW_CANDIDATE_READINGS` unset: it shows readings no Jyotishi has approved. The container runs without administrator rights and listens on `PORT`.
   Rate limits go by network address. Behind a host's proxy every visitor appears to come from the proxy, so they would share one limit. Before opening the site, find out how the host passes on the visitor's address, set `FORWARDED_ALLOW_IPS` to match, and check that a visitor cannot forge it.
5. **Web.** Settings: the three in `apps/web/.env.example`. All are public.

## Release steps
1. Checks pass on the pull request.
2. Migrations run on staging, then the two-user tests.
3. API is released, then the web app.
4. Smoke test: health, sign-in and, from Phase 2, one known chart.
5. Founder approves production.

Roll back by returning to the previous API revision and web deployment. Database changes add first and remove in a later release, so the old version keeps working.

## Secrets
Kept in each host's secret store. The browser receives only the Supabase URL and publishable key. The server database password and AI keys stay in the API.

## Before launch
Restore a backup into a scratch project and time it. Set budget alerts. Write the incident contact list.

## The site without accounts

On 26 December 2026 the founder approved opening medhodya.vercel.app to everyone. It has no accounts and no database.

- `vercel.json` puts the web app and the API container in one Vercel project, in Mumbai (`bom1`). `/api/` goes to the container. Vercel Services and containers are both in beta.
- Only the branch `private-test-link` is built. Each push makes a preview, which only someone signed in to the Vercel account can open. After checks, build the same commit again as a production deployment, and the public address shows it. Do not promote the preview itself: it has the preview's settings, with the reviewer's desk open.
- To close the site again, set Vercel Authentication back to all deployments.

| Setting | Value | Why |
|---|---|---|
| `NEXT_PUBLIC_TEST_SITE` | `1` | Hides sign-up, sign-in and settings, and shows the notice and terms for a site without accounts |
| `MEDHODYA_TEST_SITE` | `true` | The API starts without a database and leaves out the account endpoints |
| `PORT` | `8000` | The port the container listens on |
| `FORWARDED_ALLOW_IPS` | `*` | The container can only be reached through Vercel, which overwrites `X-Forwarded-For` |
| `MEDHODYA_REVIEW_DESK` and `NEXT_PUBLIC_REVIEW_DESK` | `true` and `1`, for Preview only | Opens the reviewer's desk. It quotes rules nobody has approved, so it stays closed on the public address |
| `GEMINI_API_KEY` | Optional, Sensitive | Lets Gemini word general answers for people who allow it. Without it everything else works |

Never set `MEDHODYA_SHOW_CANDIDATE_READINGS` there. The API refuses to start with both.

### Heavy use
- The free Hobby plan includes [4 hours of computing a month](https://vercel.com/docs/plans/hobby), shared by every project in the account. Above that Vercel can [pause the whole account](https://vercel.com/docs/limits/fair-use-guidelines), not only this site.
- `limits.py` gives one address 60 seconds of computing an hour, and all visitors together 20 seconds a minute and 10 minutes a day. After that the site says it is busy. These are estimates, counted in each container's memory. Vercel starts more containers when many requests arrive at once: on 26 December 2026, calls one after another were refused after about twice the limit, and 130 at once were not refused. A restart sets them back to zero, and they are not a promise of staying inside the monthly allowance.
- Not set yet: one Vercel Firewall rule, which counts over all containers. Rate limit, path starts with `/api/`, 300 requests in 60 seconds for each IP address, answer 429. [Hobby includes one such rule](https://vercel.com/docs/vercel-firewall/vercel-waf/rate-limiting) and a million allowed requests.
- Look at Usage in Vercel every week. If it nears the allowance, lower the day's share in `limits.py`.
