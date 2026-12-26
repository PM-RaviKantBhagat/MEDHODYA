import type { NextConfig } from "next";
import createNextIntlPlugin from "next-intl/plugin";

const connect = [process.env.NEXT_PUBLIC_API_URL, process.env.NEXT_PUBLIC_SUPABASE_URL].filter(Boolean);
const dev = process.env.NODE_ENV === "development";

const csp = [
  "default-src 'self'",
  // Next.js adds inline scripts to static pages. Moving to nonces is on the Phase 10 security list.
  `script-src 'self' 'unsafe-inline'${dev ? " 'unsafe-eval'" : ""}`,
  "style-src 'self' 'unsafe-inline'",
  "img-src 'self' data:",
  "font-src 'self'",
  `connect-src 'self' ${connect.join(" ")}${dev ? " ws:" : ""}`,
  "object-src 'none'",
  "base-uri 'none'",
  "form-action 'self'",
  "frame-ancestors 'none'",
].join("; ");

const testSite = process.env.NEXT_PUBLIC_TEST_SITE === "1";
// The desk quotes rules nobody has approved, so visitors to an open site do not get it.
const deskClosed = testSite && process.env.NEXT_PUBLIC_REVIEW_DESK !== "1";
const accountPages = "sign-up|sign-in|forgot-password|reset-password|welcome|settings|account-deleted|auth/confirm";

const config: NextConfig = {
  redirects: async () =>
    [testSite && accountPages, deskClosed && "review"]
      .filter(Boolean)
      .map((pages) => ({ source: `/:locale(hi|en)/:page(${pages})`, destination: "/:locale", permanent: false })),
  poweredByHeader: false,
  headers: async () => [
    {
      source: "/:path*",
      headers: [
        { key: "Content-Security-Policy", value: csp },
        { key: "Referrer-Policy", value: "no-referrer" }, // emailed links carry a one-time code in the address
        { key: "X-Content-Type-Options", value: "nosniff" },
        { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
        { key: "Strict-Transport-Security", value: "max-age=31536000" },
      ],
    },
  ],
};

export default createNextIntlPlugin("./src/i18n/request.ts")(config);
