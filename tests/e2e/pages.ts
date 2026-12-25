import { readFileSync } from "node:fs";
import AxeBuilder from "@axe-core/playwright";
import { expect, type Locator, type Page } from "@playwright/test";

export const messages = {
  hi: JSON.parse(readFileSync("apps/web/messages/hi.json", "utf8")),
  en: JSON.parse(readFileSync("apps/web/messages/en.json", "utf8")),
};

/** Parts of the site that work. The rest must say they are not available yet. */
export const BUILT = ["kundli", "panchang", "marriage", "muhurat", "career", "life-journey", "reports", "library", "companion"];

export async function accessible(page: Page) {
  // Colours are judged once the page has settled. Endless animations, such as twinkling stars, are not waited for.
  await page.evaluate(() =>
    Promise.allSettled(document.getAnimations().filter((a) => a.effect?.getTiming().iterations !== Infinity).map((a) => a.finished)),
  );
  const { violations } = await new AxeBuilder({ page }).analyze();
  expect(violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target).join(", ")}`)).toEqual([]);
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(overflow, "the page must not scroll sideways").toBeLessThanOrEqual(0);
}

/** Fills in 17 May 1990, 6:30 am, Pune. */
export async function fillBirth(page: Page, lang: "hi" | "en", form: Page | Locator = page) {
  const t = messages[lang].kundli;
  await form.getByLabel(t.day, { exact: true }).fill("17");
  await form.getByLabel(t.month, { exact: true }).selectOption("5");
  await form.getByLabel(t.year, { exact: true }).fill("1990");
  await form.getByLabel(t.hour, { exact: true }).fill("6");
  await form.getByLabel(t.minute, { exact: true }).fill("30");
  await form.getByLabel(t.period, { exact: true }).selectOption("am");
  const box = form.getByRole("combobox", { name: t.place });
  await box.pressSequentially("pune");
  await expect(page.locator("[role=option]").first()).toBeVisible();
  await box.press("Enter");
}

export const onDevice = (page: Page) => page.evaluate(() => JSON.stringify([{ ...localStorage }, { ...sessionStorage }, document.cookie]));
