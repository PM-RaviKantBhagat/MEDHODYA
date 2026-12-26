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
    await expect(page.locator("[data-summary]")).toHaveCount(0);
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

  test(`${lang}: Life Journey ends with one long summary of approved statements`, async ({ page }) => {
    await page.goto(`/${lang}/features/life-journey`, { waitUntil: "networkidle" });
    const report = await birth(page, t.reports.lifeJourney.submit);
    const s = t.reports.lifeJourney.summary;
    const summary = page.locator("[data-summary]");
    for (const title of [s.title, s.you, s.parts, t.summary.past, t.summary.now, t.summary.coming, t.summary.whole])
      await expect(summary.getByRole("heading", { name: title, exact: true })).toBeVisible();
    const text = await summary.innerText();
    type Passage = { certain: boolean; kind: string; points: { text: string; comes: boolean }[] };
    for (const p of report.passages as Passage[])
      for (const { text: words, comes } of p.points) if (p.certain && comes) expect(text).toContain(words);
    // Each planet is described once; later periods point back to it.
    for (const { lord } of report.periods) {
      const kind = report.rulers[lord].kind;
      if (kind && kind !== "open") expect(text.split(t.summary.kind[kind as "good"].replace("{planet}", t.kundli.planets[lord as "sun"])).length).toBe(2);
    }
    await expect(summary.getByText(r.care)).toBeVisible();
    await expect(summary.getByText(t.report.reviewers)).toBeVisible();
    await page.getByRole("link", { name: t.summary.jump }).click();
    await expect(summary).toBeInViewport();
    await accessible(page);
  });

  test(`${lang}: Kundli ends with one long summary of the whole chart`, async ({ page }) => {
    await page.goto(`/${lang}/features/kundli`, { waitUntil: "networkidle" });
    const answer = page.waitForResponse(/charts\/calculate/);
    const report = await birth(page, t.kundli.submit);
    const chart = await (await answer).json();
    const s = t.kundliSummary;
    const summary = page.locator("[data-summary]");
    for (const title of [s.title, s.lagnaMoon, s.planets, s.houses, s.areas, s.yogas, t.summary.now])
      await expect(summary.getByRole("heading", { name: title, exact: true })).toBeVisible();
    const text = await summary.innerText();
    type Passage = { certain: boolean; points: { text: string; comes: boolean }[] };
    for (const p of report.passages as Passage[])
      for (const { text: words, comes } of p.points) if (p.certain && comes) expect(text).toContain(words);
    for (const [name, p] of Object.entries(chart.planets as Record<"sun", { sign: number; house: number }>))
      expect(text).toContain(
        `${t.kundli.planets[name as "sun"]}: ${s.signHouse}`.replace("{sign}", t.kundli.signs[p.sign - 1]).replace("{house}", String(p.house)),
      );
    // Counted from the Lagna, each house has the sign that its lord rules, as the server gave it.
    for (let house = 1; house <= 12; house++)
      expect(text).toContain(`${s.number.replace("{house}", String(house))}: ${s.house.split("{about}")[0].replace("{sign}", t.kundli.signs[(chart.ascendant.sign + house - 2) % 12])}`);
    for (const yoga of chart.yogas.found) if (yoga.certain) expect(text).toContain(t.yogas.list[yoga.name as "adhi"].rule);
    await expect(summary.getByText(r.care)).toBeVisible();
    await expect(summary.getByText(t.report.reviewers)).toBeVisible();
    await page.getByRole("link", { name: t.summary.jump }).click();
    await expect(summary).toBeInViewport();
    await accessible(page);
  });

  test(`${lang}: without a birth time the Kundli summary leaves out houses and periods`, async ({ page }) => {
    await page.goto(`/${lang}/features/kundli`, { waitUntil: "networkidle" });
    await page.getByRole("radio", { name: t.kundli.unknown, exact: true }).check();
    await page.getByLabel(t.kundli.day, { exact: true }).fill("17");
    await page.getByLabel(t.kundli.month, { exact: true }).selectOption("5");
    await page.getByLabel(t.kundli.year, { exact: true }).fill("1990");
    await page.getByRole("combobox", { name: t.kundli.place }).pressSequentially("pune");
    await expect(page.locator("[role=option]").first()).toBeVisible();
    await page.getByRole("combobox", { name: t.kundli.place }).press("Enter");
    await page.getByRole("button", { name: t.kundli.submit }).click();
    const s = t.kundliSummary;
    const summary = page.locator("[data-summary]");
    await expect(summary.getByText(s.noHouses)).toBeVisible();
    await expect(summary.getByRole("heading", { name: s.planets, exact: true })).toBeVisible();
    for (const title of [s.houses, s.yogas, t.summary.now]) await expect(summary.getByRole("heading", { name: title, exact: true })).toHaveCount(0);
    await accessible(page);
  });

  test(`${lang}: Career keeps to work, money, name and learning`, async ({ page }) => {
    await page.goto(`/${lang}/features/career`, { waitUntil: "networkidle" });
    await birth(page, t.reports.career.submit);
    await expect(page.locator("[data-area=work]")).toBeVisible();
    await expect(page.locator("[data-area=marriage]")).toHaveCount(0);
    await accessible(page);
  });

  test(`${lang}: Career ends with one long summary, on work, money, name and learning only`, async ({ page }) => {
    await page.goto(`/${lang}/features/career`, { waitUntil: "networkidle" });
    const report = await birth(page, t.reports.career.submit);
    const { summary: s, book } = t.reports.career;
    const summary = page.locator("[data-summary]");
    for (const title of [s.title, s.work, s.houses, s.areas, t.summary.now, t.summary.coming, t.summary.whole])
      await expect(summary.getByRole("heading", { name: title, exact: true })).toBeVisible();
    await expect(summary.getByRole("heading", { name: t.summary.past, exact: true })).toHaveCount(0);
    const text = await summary.innerText();
    expect(text).toContain(book.bookSays.replace("{says}", book.person.mars)); // Mars is in the 10th from the Lagna
    const kept = ["work", "money", "name", "learning"];
    type Passage = { certain: boolean; points: { area: string; text: string; comes: boolean }[] };
    for (const p of report.passages as Passage[])
      for (const { area, text: words, comes } of p.points) if (p.certain && comes && kept.includes(area)) expect(text).toContain(words);
    for (const area of ["marriage", "family", "travel"] as const) expect(text).not.toContain(`${r.areas[area]}:`);
    const now = report.periods.find((p: { running: boolean }) => p.running).lord as "sun";
    expect(text).toContain(r.trade.replace("{planet}", t.kundli.planets[now]).replace("{work}", book.trade[now]));
    await expect(summary.getByText(r.care)).toBeVisible();
    await page.getByRole("link", { name: t.summary.jump }).click();
    await expect(summary).toBeInViewport();
    await accessible(page);
  });
}
