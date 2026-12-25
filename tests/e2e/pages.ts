import { readFileSync } from "node:fs";
import AxeBuilder from "@axe-core/playwright";
import { expect, type Page } from "@playwright/test";

export const messages = {
  hi: JSON.parse(readFileSync("apps/web/messages/hi.json", "utf8")),
  en: JSON.parse(readFileSync("apps/web/messages/en.json", "utf8")),
};

/** Parts of the site that work. The rest must say they are not available yet. */
export const BUILT = ["kundli", "panchang"];

export async function accessible(page: Page) {
  const { violations } = await new AxeBuilder({ page }).analyze();
  expect(violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target).join(", ")}`)).toEqual([]);
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(overflow, "the page must not scroll sideways").toBeLessThanOrEqual(0);
}
