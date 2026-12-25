# Deployment guide

Status: plan only. Nothing is deployed.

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
