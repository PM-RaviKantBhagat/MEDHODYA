import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "tests/e2e",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  reporter: process.env.CI ? [["github"], ["html", { open: "never" }]] : "list",
  use: {
    baseURL: "http://127.0.0.1:3000",
    channel: process.env.PLAYWRIGHT_CHANNEL,
    viewport: { width: 360, height: 740 }, // a small, low-cost phone
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
  },
  webServer: {
    command: "npm start -- --production",
    // A new start is ready when both the web app and the API answer. Playwright's own check covers one address.
    ...(process.env.CI ? { wait: { stdout: /4\/4 Ready/ } } : { url: "http://127.0.0.1:8000/api/v1/health" }),
    // The tests also cover readings that wait for a Jyotishi. Users do not get them. A site you started
    // yourself needs the same variable.
    env: { MEDHODYA_SHOW_CANDIDATE_READINGS: "true" },
    timeout: 600_000,
    reuseExistingServer: !process.env.CI,
    gracefulShutdown: { signal: "SIGTERM", timeout: 5_000 },
  },
});
