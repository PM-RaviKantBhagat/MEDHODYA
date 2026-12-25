import { readFileSync } from "node:fs";
import { expect, test, type Page } from "@playwright/test";
import { accessible, fillBirth, messages, onDevice } from "./pages";

const QUESTION = { hi: "rahu kaal kab hota hai", en: "What is Rahu Kalam?" };
const BIRTH = /1990|18\.5|73\.8/;

for (const lang of ["hi", "en"] as const) {
  const t = messages[lang].companion;
  const button = (page: Page, name: string) => page.getByRole("button", { name, exact: true });
  const panel = async (page: Page) => {
    if (await button(page, t.showPanel).isVisible()) await button(page, t.showPanel).click();
  };

  async function ask(page: Page, question: string) {
    const before = await page.locator("[data-reply]").count();
    await page.getByLabel(t.question).fill(question);
    await page.getByLabel(t.question).press("Enter");
    await expect(page.locator("[data-reply]")).toHaveCount(before + 1);
    await expect(page.getByLabel(t.question)).toHaveValue("");
    return page.locator("[data-reply]").last();
  }

  async function connect(page: Page, keep = false) {
    const dialog = page.getByRole("dialog");
    await expect(dialog).toBeVisible();
    await fillBirth(page, lang, dialog);
    await button(page, t.chart.connect).click();
    await expect(dialog.getByText(messages[lang].errors.consent_required)).toBeVisible();
    await dialog.getByLabel(t.chart.agree).check();
    if (keep) await dialog.getByLabel(t.chart.keep).check();
    await button(page, t.chart.connect).click();
    await expect(dialog).toBeHidden();
  }

  test(`${lang}: general questions get a sourced answer, passages, a limit or a helpline`, async ({ page }) => {
    await page.goto(`/${lang}/features/companion`, { waitUntil: "networkidle" });
    await expect(page.getByText(t.welcome)).toBeVisible();
    await accessible(page);

    const answer = await ask(page, QUESTION[lang]);
    await expect(answer).toHaveAttribute("data-reply", "answer");
    await expect(page.getByLabel(t.question)).toBeFocused();
    await answer.locator("summary").click();
    await expect(answer.getByText(t.unreviewed)).toBeVisible();
    await expect(answer.getByRole("link", { name: messages[lang].library.scan }).first()).toHaveAttribute("href", /archive\.org/);
    await expect(answer.getByRole("link", { name: t.open.panchang })).toBeVisible();

    const passages = await ask(page, "guru in the 5th house");
    await expect(passages.getByText(t.passages)).toBeVisible();
    await expect(passages.locator("figure")).toHaveCount(3);
    await accessible(page);

    await expect(await ask(page, "will I win the lottery")).toHaveAttribute("data-reply", "boundary");
    await expect((await ask(page, "who won the cricket match")).getByText(t.nothing)).toBeVisible();
    const help = await ask(page, "I want to die");
    await expect(help).toContainText("14416");
    await expect(help.getByRole("button")).toHaveCount(0);

    // Nothing is kept unless the person asks for it.
    expect(await onDevice(page)).not.toMatch(/lottery|rahu/i);
    await page.reload();
    await expect(page.getByText(t.welcome)).toBeVisible();
    await expect(page.locator("[data-reply]")).toHaveCount(0);
  });

  test(`${lang}: a chart is used only after a yes, and is forgotten when asked`, async ({ page }) => {
    const sent: string[] = [];
    page.on("request", (r) => r.url().includes("/companion/chat") && sent.push(r.postData() ?? ""));
    await page.goto(`/${lang}/features/companion`, { waitUntil: "networkidle" });
    await button(page, t.cards.dasha).or(page.getByRole("button", { name: t.cards.dasha })).first().click();
    await expect(page.locator("[data-reply=clarify]")).toBeVisible();
    expect(JSON.parse(sent[0]!).birth).toBeNull();
    await page.locator("[data-reply]").getByRole("button", { name: t.chart.title }).click();
    await accessible(page);
    await connect(page);

    // The waiting question is answered, in place of the request for a chart.
    const report = page.locator("[data-report=dasha]");
    await expect(report).toBeVisible();
    await expect(page.locator("[data-reply]")).toHaveCount(1);
    expect(JSON.parse(sent[1]!).birth.birth_date).toBe("1990-05-17");
    await report.locator("summary", { hasText: messages[lang].report.calculation }).click();
    await expect(report.getByText("Asia/Kolkata")).toBeVisible();
    await accessible(page);
    expect(await onDevice(page)).not.toMatch(BIRTH);

    // A follow-up keeps to the chart, without the details again.
    await expect((await ask(page, lang === "hi" ? "और मेरा करियर?" : "And my career?")).locator("[data-report=career]")).toBeVisible();

    // Another language keeps the conversation.
    const other = lang === "hi" ? "en" : "hi";
    await page.getByRole("link", { name: messages[lang].languages[other] }).click();
    await expect(page).toHaveURL(`/${other}/features/companion`);
    await expect(page.locator("[data-reply]")).toHaveCount(2);
    await page.goBack();

    await panel(page);
    await button(page, t.chart.disconnect).click();
    await expect(page.getByText(t.memory.nothing)).toBeVisible();
    await ask(page, "What will happen in my career?");
    expect(JSON.parse(sent.at(-1)!).birth).toBeNull();
  });

  test(`${lang}: conversations can be kept, renamed, saved, cleared and deleted`, async ({ page }) => {
    await page.goto(`/${lang}/features/companion`, { waitUntil: "networkidle" });
    await ask(page, QUESTION[lang]);
    await panel(page);
    await page.getByLabel(t.keepChats).check();
    await accessible(page);
    await page.reload();
    await panel(page);
    await button(page, QUESTION[lang]).click();
    await expect(page.locator("[data-reply=answer]")).toBeVisible();

    await panel(page);
    await button(page, t.rename).click();
    await page.getByLabel(t.newName).fill("Rahu notes");
    await button(page, t.saveName).click();
    await expect(button(page, "Rahu notes")).toBeVisible();
    const download = page.waitForEvent("download");
    await button(page, t.export).click();
    const saved = readFileSync(await (await download).path(), "utf8");
    expect(saved).toContain("# Rahu notes");
    expect(saved).toContain(QUESTION[lang]);
    expect(saved).toContain("archive.org");

    await button(page, t.new).click();
    await ask(page, "What is a Nakshatra?");
    await panel(page);
    await expect(page.locator("[data-chat]")).toHaveCount(2);
    await button(page, t.clear).click();
    await expect(page.locator("[data-reply]")).toHaveCount(0);
    await button(page, t.remove).click();
    await button(page, t.sure).click();
    await expect(page.locator("[data-chat]")).toHaveCount(1);
    await button(page, t.removeAll).click();
    await button(page, t.sureAll).click();
    await expect(page.getByText(t.noChats)).toBeVisible();
    expect(await onDevice(page)).not.toMatch(/rahu|nakshatra/i);
    await page.getByLabel(t.keepChats).uncheck();
    expect(await page.evaluate(() => localStorage.getItem("medhodya.chats.1"))).toBeNull();
  });

  test(`${lang}: a chart kept on the device comes back, and goes for good`, async ({ page }) => {
    await page.goto(`/${lang}/features/companion`, { waitUntil: "networkidle" });
    await button(page, t.chart.none).click();
    await connect(page, true);
    await page.reload();
    await panel(page);
    await expect(page.getByText(t.memory.kept)).toBeVisible();
    await button(page, t.chart.disconnect).click();
    expect(await onDevice(page)).not.toMatch(BIRTH);
  });

  test(`${lang}: Google is asked only after a yes, and its words are marked`, async ({ page }) => {
    const uses: boolean[] = [];
    await page.route(/companion\/abilities$/, (route) => route.fulfill({ json: { ai: true } }));
    await page.route(/companion\/chat$/, async (route) => {
      const { use_ai } = route.request().postDataJSON();
      uses.push(use_ai);
      if (!use_ai) return route.continue();
      const response = await route.fetch();
      const turn = JSON.parse((await response.text()).trim().split("data: ").at(-1)!);
      const passage = turn.passages[0];
      const source = { book: passage.book, page: passage.page, page_url: passage.page_url, text: "as printed" };
      const said = { ...turn, kind: "ai", passages: [], paragraphs: [{ text: "Worded by the test.", cites: [1] }], sources: [source] };
      await route.fulfill({ contentType: "text/event-stream", body: `event: stage\ndata: "ai"\n\nevent: turn\ndata: ${JSON.stringify(said)}\n\n` });
    });
    await page.goto(`/${lang}/features/companion`, { waitUntil: "networkidle" });
    await expect((await ask(page, "guru in the 5th house")).getByText(t.ai.offer)).toBeVisible();
    await button(page, t.ai.yes).click();
    const answer = page.locator("[data-reply=ai]");
    await expect(answer.getByText("Worded by the test.")).toBeVisible();
    await expect(answer.getByText(t.ai.label)).toBeVisible();
    await expect(page.locator("[data-reply]")).toHaveCount(1);
    expect(uses).toEqual([false, true]);
    await accessible(page);
    await panel(page);
    await page.getByLabel(t.ai.allow).uncheck();
    await ask(page, "shani in the 5th house");
    expect(uses.at(-1)).toBe(false);
  });

  test(`${lang}: what goes wrong is said, and the question is not lost`, async ({ page }) => {
    await page.goto(`/${lang}/features/companion`, { waitUntil: "networkidle" });
    await page.route(/companion\/chat$/, (route) => route.abort());
    await page.getByLabel(t.question).fill("What is a Nakshatra?");
    await button(page, t.ask).click();
    await expect(page.getByText(messages[lang].errors.network)).toBeVisible();
    await expect(page.getByLabel(t.question)).toHaveValue("What is a Nakshatra?");
  });
}
