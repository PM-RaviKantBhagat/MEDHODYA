import { expect, test, type Page } from "@playwright/test";
import { accessible, messages } from "./pages";

for (const lang of ["hi", "en"] as const) {
  const t = messages[lang].matching;
  const k = messages[lang].kundli;
  // Both forms stay on the page, and only one shows.
  const field = (page: Page, name: string) => page.getByLabel(name, { exact: true }).locator("visible=true");
  const button = (page: Page, name: string) => page.getByRole("button", { name });

  async function fill(page: Page, [day, month, year]: string[], time: [string, string, "am" | "pm"] | null) {
    await field(page, k.day).fill(day!);
    await field(page, k.month).selectOption(month!);
    await field(page, k.year).fill(year!);
    if (time) {
      await field(page, k.hour).fill(time[0]);
      await field(page, k.minute).fill(time[1]);
      await field(page, k.period).selectOption(time[2]);
    } else await page.getByRole("radio", { name: k.unknown, exact: true }).check();
    await page.getByRole("combobox", { name: k.place }).pressSequentially("New Delhi");
    await page.locator("[role=option]").first().click();
  }

  test(`${lang}: two charts are matched, every point is shown, and one person can be changed`, async ({ page }) => {
    await page.goto(`/${lang}/features/marriage`);
    await fill(page, ["4", "3", "1995"], ["6", "30", "am"]);
    await accessible(page);
    await button(page, t.next).click();
    await expect(page.getByRole("heading", { name: t.groom, exact: true })).toBeFocused();
    await fill(page, ["14", "8", "1992"], ["4", "30", "pm"]);
    const [response] = await Promise.all([page.waitForResponse(/v1\/matching$/), button(page, t.submit).click()]);
    const sent = response.request().postDataJSON();
    expect([sent.bride.birth_date, sent.groom.birth_date]).toEqual(["1995-03-04", "1992-08-14"]);
    const match = await response.json();
    await expect(page.getByRole("heading", { level: 1, name: t.title })).toBeFocused();
    await expect(page.getByText(t.total.replace("{points}", String(match.lowest)), { exact: true })).toBeVisible();
    await expect(page.locator("[data-koota]")).toHaveCount(8);
    for (const koota of match.kootas) {
      const row = page.locator(`[data-koota=${koota.name}]`);
      await expect(row).toContainText(t.names[koota.name]);
      await expect(row).toContainText(t.of.replace("{points}", String(koota.points)).replace("{most}", String(koota.most)));
      for (const value of [koota.bride, koota.groom])
        await expect(row).toContainText(
          typeof value === "number" ? t.place.replace("{count}", String(value)) : koota.name === "graha_maitri" ? k.planets[value] : t.values[value],
        );
    }
    for (const person of ["bride", "groom"])
      await expect(page.getByRole("heading", { name: messages[lang].readings.marriage[person], exact: true })).toBeVisible();
    await expect(page.locator("[data-readings=ready]")).toHaveCount(2);
    await expect(page.getByText(t.care)).toBeVisible();
    await accessible(page);
    expect(page.url()).not.toMatch(/199/);
    expect(await page.evaluate(() => JSON.stringify([{ ...localStorage }, { ...sessionStorage }, document.cookie]))).not.toMatch(/1995|1992/);

    // The bride's time becomes unknown: a range, and no made-up points.
    await button(page, t.changeBride).click();
    await expect(field(page, k.year)).toHaveValue("1995");
    await page.getByRole("radio", { name: k.unknown, exact: true }).check();
    await button(page, t.next).click();
    await expect(field(page, k.year)).toHaveValue("1992");
    const [second] = await Promise.all([page.waitForResponse(/v1\/matching$/), button(page, t.submit).click()]);
    const open = await second.json();
    await expect(page.getByText(t.range.replace("{low}", open.lowest).replace("{high}", open.highest), { exact: true })).toBeVisible();
    await expect(page.getByText(t.open)).toBeVisible();
    await expect(page.locator("[data-koota]")).toHaveCount(0);
    await accessible(page);
  });
}
