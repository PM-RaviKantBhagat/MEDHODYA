import { expect, test } from "@playwright/test";
import { accessible, messages } from "./pages";

for (const lang of ["hi", "en"] as const) {
  const t = messages[lang].library;

  test(`${lang}: passages are found, each with its book, page and scan`, async ({ page }) => {
    await page.goto(`/${lang}/features/library`);
    await expect(page.getByRole("link", { name: "Brihat Jataka" })).toBeVisible();
    await accessible(page);

    await page.getByLabel(t.query).fill("शनि दशम भाव");
    await page.getByRole("button", { name: t.submit, exact: true }).click();
    await expect(page.getByRole("heading", { level: 2, name: /\d/ })).toBeFocused();
    const passages = page.locator("[data-passage]");
    await expect(passages).toHaveCount(10);
    await expect(passages.first().locator("mark").first()).toBeVisible();
    await expect(passages.first().getByRole("link", { name: t.scan })).toHaveAttribute("href", /^https:\/\/archive\.org\/details\/.+\/page\/n\d+$/);
    await expect(page.getByText(t.notice)).toBeVisible();
    await accessible(page);
    await page.getByRole("button", { name: t.more }).click();
    await expect(passages).toHaveCount(20);
    expect(page.url(), "what is searched for stays out of the address").not.toContain("?");

    // The other shelf has other books, and its own examples.
    await page.getByLabel(t.shelves.vedas).check();
    await expect(page.getByRole("link", { name: "Sama Veda" })).toBeVisible();
    await expect(page.getByRole("link", { name: "Brihat Jataka" })).toHaveCount(0);
    await page.getByRole("button", { name: t.examples.vedas[1] }).click();
    await expect(passages.first()).toHaveAttribute("data-passage", /veda/);

    await page.getByLabel(t.query).fill("qqqzzz");
    await page.getByRole("button", { name: t.submit, exact: true }).click();
    await expect(page.getByText(t.none)).toBeVisible();
    await expect(passages).toHaveCount(0);
  });
}
