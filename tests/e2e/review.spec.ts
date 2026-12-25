import { readFileSync } from "node:fs";
import { expect, test } from "@playwright/test";
import { accessible, fillBirth, messages, onDevice } from "./pages";

for (const lang of ["hi", "en"] as const) {
  const t = messages[lang];
  const r = t.report;

  test(`${lang}: a report has every part, for one subject and for the years ahead`, async ({ page }) => {
    await page.goto(`/${lang}/features/reports`, { waitUntil: "networkidle" });
    await accessible(page);
    await page.getByLabel(t.companion.chart.agree).check();
    await fillBirth(page, lang);
    await page.getByRole("button", { name: t.companion.chart.connect, exact: true }).click();
    const report = page.locator("[data-report]");
    await expect(report).toHaveAttribute("data-report", "career");
    await expect(page.getByRole("heading", { level: 2, name: t.companion.topics.career })).toBeFocused();
    for (const part of [r.found, r.meaning, r.periods, r.transits, r.placements, r.evidence, r.limitsTitle, r.calculation])
      await expect(report.getByText(part, { exact: true })).toBeVisible();
    await expect(report.getByText(r.limits.not_science)).toBeVisible();
    await expect(report.locator("tbody tr")).toHaveCount(9);
    await accessible(page);

    await page.getByRole("radio", { name: t.companion.topics.outlook, exact: true }).check();
    await page.getByRole("radio").last().check(); // ten years
    await page.getByRole("button", { name: r.make, exact: true }).click();
    await expect(report).toHaveAttribute("data-report", "outlook");

    await page.getByRole("radio", { name: t.companion.topics.marriage, exact: true }).check();
    await page.getByText(r.partnerAdd).click();
    await fillBirth(page, lang);
    await page.getByRole("button", { name: r.partnerSubmit, exact: true }).click();
    await page.getByRole("button", { name: r.make, exact: true }).click();
    await expect(report.getByText(r.match.replace("{points}", "28"))).toBeVisible(); // the same birth twice: no Nadi points
    expect(await onDevice(page)).not.toMatch(/1990/);
  });

  test(`${lang}: a reviewer reads a rule beside its page and takes the decisions away as a file`, async ({ page }) => {
    const v = t.review;
    await page.goto(`/${lang}/review`, { waitUntil: "networkidle" });
    await page.getByLabel(v.search).fill("moon.star.1");
    await page.locator("main ul button").first().click();
    const sheet = page.locator("[data-rule='brihat-jataka.moon.star.1']");
    await expect(sheet.getByText(/will be popular, skilled in work and/)).toBeVisible();
    await expect(sheet.getByText(v.noHistory)).toBeVisible();
    await accessible(page);
    await sheet.getByRole("button", { name: v.add }).click();
    await sheet.getByLabel(v.action).selectOption("reject");
    await sheet.getByLabel(v.note).fill("A test only");
    await sheet.getByRole("button", { name: v.add }).click();
    await page.getByLabel(v.by).fill("test-person");
    const download = page.waitForEvent("download");
    await page.getByRole("button", { name: v.download }).click();
    const decisions = JSON.parse(readFileSync(await (await download).path(), "utf8"));
    expect(decisions.map((d: { action: string; by: string }) => [d.action, d.by])).toEqual([["start_review", "test-person"], ["reject", "test-person"]]);
    expect(decisions[0].digest).toMatch(/^[0-9a-f]{64}$/);

    await page.getByText(v.try, { exact: true }).click();
    await fillBirth(page, lang);
    await page.getByLabel(v.search).fill("");
    await page.getByRole("button", { name: v.trySubmit }).click();
    await expect(page.getByRole("button", { name: v.tryClear })).toBeVisible();
    await expect(page.locator("main ul button").first()).toBeVisible();
  });
}
