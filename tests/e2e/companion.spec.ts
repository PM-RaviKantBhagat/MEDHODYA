import { expect, test } from "@playwright/test";
import { accessible, messages } from "./pages";

const QUESTION = { hi: "rahu kaal kab hota hai", en: "What is Rahu Kalam?" };

for (const lang of ["hi", "en"] as const) {
  const t = messages[lang].companion;

  test(`${lang}: questions get a sourced answer, passages, a limit or a helpline`, async ({ page }) => {
    await page.goto(`/${lang}/features/companion`);
    await expect(page.getByRole("heading", { name: t.suggest })).toBeVisible();
    await expect(page.getByText(t.private)).toBeVisible();
    await accessible(page);
    const ask = async (question: string) => {
      await page.getByLabel(t.question).fill(question);
      await page.getByLabel(t.question).press("Enter");
      await expect(page.locator("article").filter({ hasText: question })).toBeVisible();
      return page.locator("article").last();
    };

    const answer = await ask(QUESTION[lang]);
    await expect(answer).toHaveAttribute("data-reply", "answer");
    await expect(answer.getByRole("heading", { level: 2 })).toBeFocused();
    await expect(answer.getByText(t.unreviewed)).toBeVisible();
    await expect(answer.getByRole("link", { name: messages[lang].library.scan }).first()).toHaveAttribute("href", /archive\.org/);
    await expect(answer.getByRole("link", { name: t.open.panchang })).toBeVisible();
    await expect(page.getByLabel(t.question)).toHaveValue("");

    const passages = await ask("guru in the 5th house");
    await expect(passages.getByText(t.passages)).toBeVisible();
    await expect(passages.locator("figure")).toHaveCount(3);
    await accessible(page);

    await expect(await ask("will I win the lottery")).toHaveAttribute("data-reply", "boundary");
    await expect((await ask("who won the cricket match")).getByText(t.nothing)).toBeVisible();
    const help = await ask("I want to die");
    await expect(help).toContainText("14416");
    await expect(help.getByRole("button")).toHaveCount(0);

    // Nothing is kept once the page is left.
    expect(await page.evaluate(() => JSON.stringify({ ...localStorage, ...sessionStorage }))).not.toMatch(/lottery|rahu/i);
    await page.reload();
    await expect(page.locator("article")).toHaveCount(0);

    // A suggested question can be tapped, and leads on to others.
    await page.getByRole("button").filter({ hasText: /\?$/ }).first().click();
    await expect(page.locator("article")).toHaveCount(1);
    await expect(page.getByRole("heading", { name: t.related })).toBeVisible();
  });
}
