import { expect, test } from "@playwright/test";
import { accessible, messages } from "./pages";

for (const lang of ["hi", "en"] as const) {
  const t = messages[lang].panchang;

  test(`${lang}: today's Panchang opens at once, and another day and city can be chosen`, async ({ page }) => {
    const first = page.waitForResponse(/v1\/panchang$/);
    await page.goto(`/${lang}/features/panchang`);
    expect((await first).request().postDataJSON()).toMatchObject({ timezone: "Asia/Kolkata" });
    await expect(page.getByRole("heading", { name: t.limbs })).toBeVisible();
    await accessible(page);

    // The extra Shravana of 2023, in the dark half.
    await page.getByLabel(t.date, { exact: true }).fill("2023-08-10");
    const city = page.getByRole("combobox", { name: t.place });
    await city.fill("");
    await city.pressSequentially(lang === "hi" ? "पुणे" : "Pune");
    await page.locator("[role=option]").first().click();
    const [response] = await Promise.all([page.waitForResponse(/v1\/panchang$/), page.getByRole("button", { name: t.submit }).click()]);
    const day = await response.json();
    const row = (name: string) => page.locator("dl > div").filter({ has: page.getByText(name, { exact: true }) });
    await expect(row(t.month)).toContainText(t.adhika.replace("{month}", t.months[4]));
    await expect(row(t.weekday)).toContainText(t.weekdays[4]);
    for (const { number } of day.tithi) await expect(row(t.tithi)).toContainText(`${t.dark} ${t.tithis[(number - 1) % 15]}`);
    for (const { number } of day.karana) await expect(row(t.karana)).toContainText(t.karanas[number - 1]);
    for (const { number } of day.yoga) await expect(row(t.yoga)).toContainText(t.yogas[number - 1]);
    await expect(row(t.rahu)).toContainText(lang === "hi" ? "से" : "to");
    await expect(page.getByText(t.review)).toBeVisible();
    expect(page.url()).not.toMatch(/2023|73\./);
    await accessible(page);

    await city.fill("zz");
    await page.getByRole("button", { name: t.submit }).click();
    await expect(page.getByText(messages[lang].errors.city_required, { exact: true })).toBeVisible();
  });
}
