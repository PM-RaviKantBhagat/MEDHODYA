import { readFileSync } from "node:fs";
import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

const MAIL = "http://127.0.0.1:54324";
const messages = {
  hi: JSON.parse(readFileSync("apps/web/messages/hi.json", "utf8")),
  en: JSON.parse(readFileSync("apps/web/messages/en.json", "utf8")),
};

async function accessible(page: Page) {
  const { violations } = await new AxeBuilder({ page }).analyze();
  expect(violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target).join(", ")}`)).toEqual([]);
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(overflow, "the page must not scroll sideways").toBeLessThanOrEqual(0);
}

async function emailedLink(page: Page, to: string, type: "email" | "recovery"): Promise<string> {
  let link: string | undefined;
  await expect(async () => {
    const found = await (await page.request.get(`${MAIL}/api/v1/search?query=${encodeURIComponent(`to:${to}`)}`)).json();
    for (const { ID } of found.messages) {
      const { HTML } = await (await page.request.get(`${MAIL}/api/v1/message/${ID}`)).json();
      link ??= HTML.match(new RegExp(`href="([^"]+type=${type})"`))?.[1].replaceAll("&amp;", "&");
    }
    expect(link).toBeTruthy();
  }).toPass({ timeout: 15_000 });
  return link!;
}

for (const lang of ["hi", "en"] as const) {
  const t = messages[lang];
  const other = lang === "hi" ? "en" : "hi";

  test(`${lang}: from sign-up to a deleted account`, async ({ page, browser }) => {
    test.setTimeout(90_000);
    const email = `journey-${lang}-${Date.now()}@example.com`;
    const password = "first pass phrase";
    const newPassword = "second pass phrase";
    const button = (name: string) => page.getByRole("button", { name, exact: true });
    const heading = (name: string) => page.getByRole("heading", { level: 1, name });
    async function signIn(secret: string, l: "hi" | "en" = lang) {
      await page.goto(`/${l}/sign-in`);
      await page.getByLabel(messages[l].form.email, { exact: true }).fill(email);
      await page.getByLabel(messages[l].form.password, { exact: true }).fill(secret);
      await button(messages[l].signIn.submit).click();
    }

    // Register
    await page.goto(`/${lang}/sign-up`);
    await page.getByLabel(t.form.email, { exact: true }).fill(email);
    await page.getByLabel(t.form.password, { exact: true }).fill(password);
    await button(t.signUp.submit).click();
    await expect(heading(t.signUp.sentTitle)).toBeVisible();
    await accessible(page);

    // Not usable before the email is confirmed
    await signIn(password);
    await expect(page.getByText(t.errors.email_not_confirmed)).toBeVisible();

    // Confirm on another device
    const link = await emailedLink(page, email, "email");
    const device = await browser.newContext();
    const elsewhere = await device.newPage();
    await elsewhere.goto(link);
    await accessible(elsewhere);
    await elsewhere.getByRole("button", { name: t.confirm.emailSubmit }).click();
    await expect(elsewhere).toHaveURL(`/${lang}/welcome`);
    await device.close();

    // Sign in and agree
    await signIn(password);
    await expect(page).toHaveURL(`/${lang}/welcome`);
    await expect(page.getByLabel(t.welcome.adult)).toBeVisible();
    await accessible(page);
    await button(t.welcome.submit).click();
    await expect(page).toHaveURL(`/${lang}/welcome`); // both boxes are required
    for (const box of await page.getByRole("checkbox").all()) await box.check();
    await button(t.welcome.submit).click();
    await expect(page).toHaveURL(`/${lang}/settings`);
    await expect(page.getByText(t.purposes.adult_declaration)).toBeVisible();
    await accessible(page);

    // Change language, and find it remembered at the next sign-in
    await page.getByLabel(t.settings.displayName).fill("परीक्षण");
    await page.getByLabel(t.settings.language).selectOption(other);
    await button(t.settings.save).click();
    await expect(page).toHaveURL(`/${other}/settings`);
    await expect(page.locator("html")).toHaveAttribute("lang", other);
    await page.getByText(messages[other].nav.menu, { exact: true }).click();
    await accessible(page);
    await button(messages[other].nav.signOut).click();
    await expect(page).toHaveURL(`/${other}`);
    await signIn(password, lang);
    await expect(page).toHaveURL(`/${other}/settings`);
    const o = messages[other];

    // Export
    const download = page.waitForEvent("download");
    await button(o.settings.export).click();
    const exported = JSON.parse(readFileSync(await (await download).path(), "utf8"));
    expect(exported.account.email).toBe(email);
    expect(exported.data.profiles[0].display_name).toBe("परीक्षण");
    expect(exported.data.user_consents).toHaveLength(2);

    // Reset the password
    await page.goto(`/${lang}/forgot-password`);
    await page.getByLabel(t.form.email, { exact: true }).fill(email);
    await button(t.forgot.submit).click();
    await expect(heading(t.forgot.sentTitle)).toBeVisible();
    await page.goto(await emailedLink(page, email, "recovery"));
    await button(t.confirm.recoverySubmit).click();
    await expect(page).toHaveURL(`/${lang}/reset-password`);
    await page.getByLabel(t.form.newPassword, { exact: true }).fill(newPassword);
    await button(t.reset.submit).click();
    await expect(page.getByText(t.reset.done)).toBeVisible();

    // Delete: a wrong password changes nothing, the right one removes the account
    await page.goto(`/${lang}/settings`);
    await page.getByLabel(t.settings.deletePassword).fill(password);
    await button(t.settings.delete).click();
    await expect(page.getByText(t.errors.invalid_credentials)).toBeVisible();
    await page.getByLabel(t.settings.deletePassword).fill(newPassword);
    await button(t.settings.delete).click();
    await expect(heading(t.deleted.title)).toBeVisible();
    await accessible(page);
    await signIn(newPassword);
    await expect(page.getByText(t.errors.invalid_credentials)).toBeVisible();
  });

  test(`${lang}: public pages are accessible and unfinished parts say so`, async ({ page }) => {
    for (const path of ["", "/sign-up", "/sign-in", "/forgot-password", "/reset-password", "/settings", "/privacy", "/terms", "/no-such-page"]) {
      await page.goto(`/${lang}${path}`);
      await expect(page.locator("html")).toHaveAttribute("lang", lang);
      await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
      await accessible(page);
    }
    for (const feature of Object.keys(t.features)) {
      await page.goto(`/${lang}/features/${feature}`);
      await expect(page.getByRole("main").getByText(t.unavailable.status)).toBeVisible();
      await expect(page.getByText(t.unavailable.body)).toBeVisible();
    }
    await accessible(page);
  });
}

test("the first page follows the browser's language, and the switch keeps the page", async ({ browser }) => {
  for (const [locale, path] of [["hi-IN", "/hi"], ["en-IN", "/en"]] as const) {
    const context = await browser.newContext({ locale });
    const page = await context.newPage();
    await page.goto("/");
    await expect(page).toHaveURL(path);
    await context.close();
  }
  const page = await browser.newPage();
  await page.goto("/hi/features/kundli");
  await page.getByRole("link", { name: "English" }).click();
  await expect(page).toHaveURL("/en/features/kundli");
  await page.close();
});

test("a link that was altered or already used gives a clear message", async ({ page }) => {
  const response = await page.goto("/en/auth/confirm?token_hash=not-a-real-code&type=email");
  const headers = response!.headers();
  expect(headers["referrer-policy"]).toBe("no-referrer"); // the code in the address must not leak to other sites
  expect(headers["content-security-policy"]).toContain("frame-ancestors 'none'");
  await page.getByRole("button", { name: messages.en.confirm.emailSubmit }).click();
  await expect(page.getByText(messages.en.errors.link_expired)).toBeVisible();
});
