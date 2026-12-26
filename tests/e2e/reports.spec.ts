import { expect, test, type Page } from "@playwright/test";
import { accessible, messages } from "./pages";

for (const lang of ["hi", "en"] as const) {
  const t = messages[lang];

  async function enter(page: Page, path: string, submit: string, known = true) {
    await page.goto(`/${lang}/features/${path}`, { waitUntil: "networkidle" });
    await page.getByLabel(t.kundli.day, { exact: true }).fill("17");
    await page.getByLabel(t.kundli.month, { exact: true }).selectOption("5");
    await page.getByLabel(t.kundli.year, { exact: true }).fill("1990");
    if (known) {
      await page.getByLabel(t.kundli.hour, { exact: true }).fill("6");
      await page.getByLabel(t.kundli.minute, { exact: true }).fill("30");
      await page.getByLabel(t.kundli.period, { exact: true }).selectOption("am");
    } else await page.getByRole("radio", { name: t.kundli.unknown, exact: true }).check();
    const box = page.getByRole("combobox", { name: t.kundli.place });
    await box.pressSequentially("pune");
    await expect(page.locator("[role=option]").first()).toBeVisible();
    await box.press("Enter");
    await page.getByRole("button", { name: submit }).click();
  }

  test(`${lang}: Life Journey shows past and coming periods, and asks no other site`, async ({ page }) => {
    const outside: string[] = [];
    page.on("request", (r) => {
      if (!["127.0.0.1", "localhost"].includes(new URL(r.url()).hostname)) outside.push(r.url());
    });
    await enter(page, "life-journey", t.reports.lifeJourney.submit);
    await expect(page.getByRole("heading", { level: 1, name: t.features["life-journey"].name })).toBeFocused();
    await expect(page.locator("h2:visible")).toHaveCount(6);
    await expect(page.getByText(t.reports.lifeJourney.note)).toBeVisible();
    await accessible(page);
    expect(outside).toEqual([]);

    await enter(page, "life-journey", t.reports.lifeJourney.submit, false);
    await expect(page.getByText(t.reports.needsTime)).toBeVisible();
  });

  test(`${lang}: Career shows positions and periods, and what the book says`, async ({ page }) => {
    const reply = page.waitForResponse(/career-analysis/);
    await enter(page, "career", t.reports.career.submit);
    const { chart, work } = await (await reply).json();
    await expect(page.getByRole("heading", { level: 1, name: t.features.career.name })).toBeFocused();
    await expect(page.locator("table tbody tr")).toHaveCount(9);
    const signs = t.kundli.signs;
    const planets = Object.entries(chart.planets as Record<string, { sign: number; house: number; d10: number }>);
    for (const [name, p] of planets) {
      const row = page.locator("tbody tr").filter({ has: page.getByRole("rowheader", { name: t.kundli.planets[name], exact: true }) });
      await expect(row.locator("td")).toHaveText([signs[p.sign - 1], String(p.house), signs[p.d10 - 1]]);
    }
    expect(signs[chart.planets.sun.sign - 1]).toBe(signs[1]); // 17 May: the Sun is in Taurus
    await expect(page.getByText(t.reports.career.note)).toBeVisible();
    const { book } = t.reports.career;
    expect(work.sources.map((x: { kind: string; planet: string }) => [x.kind, x.planet])).toEqual([["tenth", "mars"]]);
    await expect(page.getByText(book.bookSays.replace("{says}", book.person.mars), { exact: true })).toBeVisible(); // the summary has it inside a longer paragraph
    await expect(page.getByText(book.review)).toBeVisible();
    await accessible(page);
    await page.getByRole("button", { name: t.reports.change }).click();
    await expect(page.getByLabel(t.kundli.year, { exact: true })).toHaveValue("1990");
  });
}
