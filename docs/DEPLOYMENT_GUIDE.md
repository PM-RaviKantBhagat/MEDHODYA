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

## Private test link

A copy of the Kundli page for trying it on a phone. It has no accounts and no database, and is not the public launch.

- `vercel.json` puts the web app and the API container in one Vercel project, in Mumbai (`bom1`). `/api/` goes to the container. Vercel Services and containers are both in beta.
- Vercel Authentication covers every deployment. People without a Vercel login get in with one shareable link, which can be revoked.
- Only the branch `private-test-link` is built.

| Setting | Value | Why |
|---|---|---|
| `NEXT_PUBLIC_TEST_SITE` | `1` | Hides sign-up, sign-in and settings, and shows the test notice |
| `MEDHODYA_TEST_SITE` | `true` | The API starts without a database and leaves out the account endpoints |
| `PORT` | `8000` | The port the container listens on |
| `FORWARDED_ALLOW_IPS` | `*` | The container can only be reached through Vercel, which overwrites `X-Forwarded-For` |
| `GEMINI_API_KEY` | Optional, Sensitive | Lets Gemini word general answers for people who allow it. Without it everything else works |

Never set `MEDHODYA_SHOW_CANDIDATE_READINGS` there. The API refuses to start with both.

Rate limits are counted in each container's memory, so they are looser when Vercel runs more than one.
