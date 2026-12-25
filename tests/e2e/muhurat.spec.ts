import { expect, test } from "@playwright/test";
import { accessible, messages } from "./pages";

for (const lang of ["hi", "en"] as const) {
  const t = messages[lang].muhurat;

  test(`${lang}: times are found for an occasion, with what was left out and what is not checked`, async ({ page }) => {
    await page.goto(`/${lang}/features/muhurat`);
    await accessible(page);
    await page.getByLabel(t.occasion).selectOption({ label: t.occasions.marriage });
    // Marriage is closed until Makara Sankranti, and Jupiter is still in Leo for some days after it.
    await page.getByLabel(t.from, { exact: true }).fill("2026-12-25");
    const [response] = await Promise.all([page.waitForResponse(/v1\/muhurat$/), page.getByRole("button", { name: t.submit }).click()]);
    const found = await response.json();
    expect(found.days.length).toBeGreaterThan(3);
    await expect(page.locator("[data-day]")).toHaveCount(found.days.length);
    await expect(page.getByRole("heading", { level: 2, name: new RegExp(`${found.days.length}`) })).toBeFocused();
    await expect(page.locator(`[data-day="${found.days[0].date}"]`)).toContainText(t.cautions.jupiter_simha);
    await expect(page.getByText(t.ask)).toBeVisible();
    await expect(page.getByText(t.review)).toBeVisible();
    await expect(page.getByRole("heading", { name: t.closedTitle })).toBeVisible();
    expect(page.url()).not.toMatch(/2026|77\./);
    await accessible(page);

    const city = page.getByRole("combobox", { name: messages[lang].panchang.place });
    await city.fill("zz");
    await page.getByRole("button", { name: t.submit }).click();
    await expect(page.getByText(messages[lang].errors.city_required, { exact: true })).toBeVisible();
  });
}
