import { expect, test, type Page } from "@playwright/test";
import { accessible, messages } from "./pages";

for (const lang of ["hi", "en"] as const) {
  const t = messages[lang];
  const r = t.readings;

  async function birth(page: Page, submit: string) {
    await page.getByLabel(t.kundli.day, { exact: true }).fill("17");
    await page.getByLabel(t.kundli.month, { exact: true }).selectOption("5");
    await page.getByLabel(t.kundli.year, { exact: true }).fill("1990");
    await page.getByLabel(t.kundli.hour, { exact: true }).fill("6");
    await page.getByLabel(t.kundli.minute, { exact: true }).fill("30");
    await page.getByLabel(t.kundli.period, { exact: true }).selectOption("am");
    const box = page.getByRole("combobox", { name: t.kundli.place });
    await box.pressSequentially("pune");
    await expect(page.locator("[role=option]").first()).toBeVisible();
    await box.press("Enter");
    const [reply] = await Promise.all([page.waitForResponse(/v1\/readings$/), page.getByRole("button", { name: submit }).click()]);
    await expect(page.locator("[data-readings=ready]")).toBeVisible();
    return reply.json();
  }

  test(`${lang}: Kundli shows what the books say by part of life, with the page of each passage`, async ({ page }) => {
    await page.goto(`/${lang}/features/kundli`, { waitUntil: "networkidle" });
    const report = await birth(page, t.kundli.submit);
    const box = page.locator("[data-readings]");
    await expect(box.getByText(r.care)).toBeVisible();
    await expect(box.getByText(r.review)).toBeVisible();
    for (const area of ["work", "money", "marriage"]) {
      const row = box.locator(`[data-area=${area}]`);
      for (const p of report.passages.flatMap((p: { points: { area: string; text: string }[] }) => p.points))
        if (p.area === area) await expect(row).toContainText(p.text);
    }
    await expect(box.locator("[data-period]")).toHaveCount(1); // the running Mahadasha
    await box.locator("summary", { hasText: String(report.passages.length) }).click();
    await expect(box.locator("a[href*='archive.org']").last()).toBeVisible();
    await accessible(page);
    expect(await page.evaluate(() => JSON.stringify([{ ...localStorage }, { ...sessionStorage }, document.cookie]))).not.toMatch(/1990/);
  });

  test(`${lang}: before approval only the places and pages are shown`, async ({ page }) => {
    const bare = { standing: null, good: null, hard: null, points: [], note: null, quote: null, partly: false };
    await page.route(/v1\/readings$/, async (route) => {
      const response = await route.fetch();
      const full = await response.json();
      const passages = full.passages.map((p: object) => ({ ...p, ...bare }));
      await route.fulfill({ response, json: { ...full, withheld: true, hidden: [], rulers: {}, passages } });
    });
    await page.goto(`/${lang}/features/kundli`, { waitUntil: "networkidle" });
    await birth(page, t.kundli.submit);
    const box = page.locator("[data-withheld]");
    await expect(box.getByText(r.withheld.why)).toBeVisible();
    await expect(page.locator("[data-area]")).toHaveCount(0);
    await expect(page.locator("[data-readings]").getByText(r.kundli.intro)).toHaveCount(0);
    await box.locator("summary").click();
    await expect(box.locator("a[href*='archive.org']").first()).toBeVisible();
    await accessible(page);
  });

  test(`${lang}: Life Journey opens each period`, async ({ page }) => {
    await page.goto(`/${lang}/features/life-journey`, { waitUntil: "networkidle" });
    const report = await birth(page, t.reports.lifeJourney.submit);
    const periods = page.locator("[data-period]");
    await expect(periods).toHaveCount(report.periods.length);
    const last = periods.last();
    await last.locator("summary").first().click();
    const lord = report.periods.at(-1).lord;
    if (report.rulers[lord].kind) await expect(last.getByText(r.kind[report.rulers[lord].kind].name).first()).toBeVisible();
    await accessible(page);
  });

  test(`${lang}: Career keeps to work, money, name and learning`, async ({ page }) => {
    await page.goto(`/${lang}/features/career`, { waitUntil: "networkidle" });
    await birth(page, t.reports.career.submit);
    await expect(page.locator("[data-area=work]")).toBeVisible();
    await expect(page.locator("[data-area=marriage]")).toHaveCount(0);
    await accessible(page);
  });

  test(`${lang}: the Companion shows the books on one's own chart`, async ({ page }) => {
    await page.goto(`/${lang}/features/companion`, { waitUntil: "networkidle" });
    await page.getByLabel(t.companion.question).fill(lang === "hi" ? "मेरी शादी कब होगी?" : "When will I get married?");
    await page.getByRole("button", { name: t.companion.ask, exact: true }).click();
    await page.getByText(r.companion.open).click();
    await birth(page, r.companion.submit);
    await expect(page.locator("[data-area=marriage]")).toBeVisible();
    await expect(page.locator("[data-area=money]")).toHaveCount(0);
    await accessible(page);
  });
}
