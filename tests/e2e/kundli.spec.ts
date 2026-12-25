import { expect, test, type Page } from "@playwright/test";
import { accessible, BUILT, messages } from "./pages";

const PLANETS = ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu", "ketu"];
const DIVISIONS = ["sign", "d9", "d10"];

for (const lang of ["hi", "en"] as const) {
  const t = messages[lang].kundli;
  const errors = messages[lang].errors;
  const radio = (page: Page, name: string) => page.getByRole("radio", { name, exact: true });
  const submit = (page: Page) => page.getByRole("button", { name: t.submit }).click();
  const result = (page: Page) => page.getByRole("heading", { level: 1, name: t.resultTitle, exact: true });

  async function fillDate(page: Page, day: string, month: string, year: string) {
    await page.getByLabel(t.day, { exact: true }).fill(day);
    await page.getByLabel(t.month, { exact: true }).selectOption(month);
    await page.getByLabel(t.year, { exact: true }).fill(year);
  }
  async function fillTime(page: Page, hour: string, minute: string, period: "am" | "pm") {
    await page.getByLabel(t.hour, { exact: true }).fill(hour);
    await page.getByLabel(t.minute, { exact: true }).fill(minute);
    await page.getByLabel(t.period, { exact: true }).selectOption(period);
  }
  async function choosePlace(page: Page, typed: string) {
    const box = page.getByRole("combobox", { name: t.place });
    await box.pressSequentially(typed);
    await expect(page.locator("[role=option]").first()).toBeVisible();
    await box.press("Enter");
    await expect(page.locator("[role=option]")).toHaveCount(0);
  }

  test(`${lang}: a Kundli from an exact time, drawn as calculated`, async ({ page }) => {
    await page.goto(`/${lang}/features/kundli`, { waitUntil: "networkidle" }); // the sky answers typing only once the page is live
    await fillDate(page, "17", "5", "1990");
    await fillTime(page, "12", "30", "pm");
    await expect(page.locator(".sky-window p")).toHaveText(messages[lang].sky.phases.day); // a wrong AM or PM can be seen
    await fillTime(page, "12", "30", "am");
    await expect(page.locator(".sky-window p")).toHaveText(messages[lang].sky.phases.night);
    await submit(page);
    await expect(result(page)).toHaveCount(0); // a place is required
    await choosePlace(page, lang === "hi" ? "पुणे" : "poona");
    await accessible(page);

    const [response] = await Promise.all([page.waitForResponse(/charts\/calculate/), submit(page)]);
    expect(response.request().postDataJSON()).toMatchObject({ birth_date: "1990-05-17", local_time: "00:30:00", timezone: "Asia/Kolkata" });
    const chart = await response.json();
    await expect(result(page)).toBeFocused();
    await accessible(page);

    // Every planet is drawn once, in the sign the engine gave, in all six drawings.
    for (const division of DIVISIONS) {
      await radio(page, t.divisions[division]).check();
      for (const style of ["north", "south"]) {
        await radio(page, t[style]).check();
        for (const name of ["lagna", ...PLANETS]) {
          const position = name === "lagna" ? chart.ascendant : chart.planets[name];
          const bracketed = position.retrograde && name !== "rahu" && name !== "ketu";
          const mark = bracketed ? `(${t.short[name]})` : t.short[name];
          const drawn = await page.locator("svg.kundli g").evaluateAll(
            (cells, wanted) =>
              cells
                .filter((c) => [...c.querySelectorAll(".kundli-planet")].flatMap((x) => x.textContent!.split(" ")).includes(wanted))
                .map((c) => Number((c as SVGElement).dataset.sign)),
            mark,
          );
          expect(drawn, `${name} in ${division}, ${style}`).toEqual([position[division]]);
        }
      }
      // In the North Indian drawing the first house is the Lagna.
      await radio(page, t.north).check();
      await expect(page.locator("svg.kundli g").first()).toHaveAttribute("data-sign", String(chart.ascendant[division]));
    }
    for (const name of PLANETS) {
      const row = page.getByRole("region", { name: t.tableTitle }).getByRole("row").filter({ has: page.getByRole("rowheader", { name: t.planets[name] }) });
      await expect(row).toContainText(t.signs[chart.planets[name].sign - 1]);
      await expect(row).toContainText(t.nakshatras[chart.planets[name].nakshatra - 1]);
    }

    // The sky puts every planet on the right side of the horizon, and its buttons read out the engine's values.
    const reading = page.locator(".reading");
    const wheel = page.getByRole("group", { name: messages[lang].sky.birth });
    for (const name of PLANETS) {
      const p = chart.planets[name];
      await wheel.getByRole("button", { name: t.planets[name] }).click();
      await expect(reading.locator(".reading-sign")).toHaveText(t.signs[p.sign - 1]);
      const ahead = (chart.ascendant.sign - p.sign) * 30 + chart.ascendant.degree - p.degree;
      await expect(reading).toContainText(messages[lang].sky[(ahead + 360) % 360 < 180 ? "above" : "below"]);
    }

    // The Dasha list has every main period and opens the one that is running today.
    const dasha = page.locator("section").filter({ has: page.getByRole("heading", { name: t.dasha.title }) });
    const main = dasha.locator("> ul > li > details");
    await expect(main).toHaveCount(chart.dasha.periods.length);
    const today = new Date().toISOString();
    const running = chart.dasha.periods.findIndex((p: { start: string; end: string }) => p.start <= today && today < p.end);
    await expect(main.nth(running)).toHaveAttribute("open", "");
    await expect(main.nth(running).locator("> summary")).toContainText(t.planets[chart.dasha.periods[running].lord]);
    await expect(main.nth(running).locator("> summary")).toContainText(t.dasha.now);
    await main.nth(1).locator("> summary").click();
    await main.nth(1).locator("details > summary").first().click();
    await expect(main.nth(1).locator("details").first().locator("li")).toHaveCount(9);
    await expect(dasha).toContainText(t.dasha.review);

    // Every Yoga the engine found is named, with its source, and Mangal Dosha is answered either way.
    const words = messages[lang].yogas;
    const yogas = page.locator("section").filter({ has: page.getByRole("heading", { name: words.title, exact: true }) });
    const names: string[] = chart.yogas.found.map((y: { name: string }) => y.name);
    for (const name of new Set([...names, "mangal_dosha"]))
      await expect(yogas.getByRole("heading", { name: words.list[name].name, exact: true })).toBeVisible();
    await expect(yogas.getByRole("listitem")).toHaveCount(new Set([...names, "mangal_dosha"]).size);
    await expect(yogas).toContainText(words.review);

    const points = page.getByRole("region", { name: messages[lang].ashtakavarga.title }).locator("tbody tr");
    await expect(points).toHaveCount(12);
    const order = PLANETS.slice(0, 7);
    for (const i of [0, 11])
      await expect(points.nth(i).locator("td")).toHaveText([...order.map((p) => String(chart.ashtakavarga.points[p][i])), String(chart.ashtakavarga.totals[i])]);

    const strengths = page.getByRole("region", { name: messages[lang].shadbala.title }).locator("tbody tr");
    await expect(strengths).toHaveCount(7);
    for (const [i, planet] of order.entries())
      await expect(strengths.nth(i).locator("td").first()).toHaveText(chart.shadbala.planets[planet].total.toFixed(1));
    await accessible(page);

    // Nothing about the birth is kept in the address or the browser, and the details can be changed.
    expect(page.url()).not.toMatch(/1990|18\.5/);
    const stored = await page.evaluate(() => JSON.stringify([{ ...localStorage }, { ...sessionStorage }, document.cookie]));
    expect(stored).not.toMatch(/1990|73\.8/);
    await page.getByRole("button", { name: t.change }).click();
    await expect(page.getByLabel(t.year, { exact: true })).toHaveValue("1990");
  });

  test(`${lang}: the home page shows the sky of this moment`, async ({ page }) => {
    const [response] = await Promise.all([page.waitForResponse(/charts\/calculate/), page.goto(`/${lang}`)]);
    const { planets } = await response.json();
    await expect(page.locator(".reading-sign")).toHaveText(t.signs[planets.moon.sign - 1]);
    await page.getByRole("group", { name: messages[lang].sky.pick }).getByRole("button", { name: t.planets.saturn }).click();
    await expect(page.locator(".reading-sign")).toHaveText(t.signs[planets.saturn.sign - 1]);
    await accessible(page);
  });

  test(`${lang}: the menu marks only the parts that are not built`, async ({ page }) => {
    await page.goto(`/${lang}`);
    await page.getByText(messages[lang].nav.menu, { exact: true }).click();
    const menu = page.getByRole("navigation", { name: messages[lang].nav.main });
    const waiting = messages[lang].unavailable.status;
    await expect(menu.getByRole("link").filter({ hasText: messages[lang].features.kundli.name })).not.toContainText(waiting);
    await expect(menu.getByText(waiting)).toHaveCount(Object.keys(messages[lang].features).length - BUILT.length);
  });

  test(`${lang}: rough and unknown birth times say what is not settled`, async ({ page }) => {
    await page.goto(`/${lang}/features/kundli`);
    await fillDate(page, "17", "5", "1950");
    await choosePlace(page, "Kolkata");
    await radio(page, t.approximate).check();
    await fillTime(page, "6", "0", "pm");
    await page.getByLabel(t.uncertainty).selectOption("120");
    await submit(page);
    await expect(page.getByText(t.warnings.birth_time_approximate)).toBeVisible();
    await expect(page.getByText(t.warnings.historical_offset_check)).toBeVisible();
    await expect(page.getByText(t.dasha.unsettledRough).or(page.getByText(t.dasha.intro))).toBeVisible();
    await accessible(page);

    await page.getByRole("button", { name: t.change }).click();
    await radio(page, t.unknown).check();
    await submit(page);
    await expect(page.getByText(t.warnings.birth_time_unknown)).toBeVisible();
    await expect(page.getByText(t.notSettled)).toBeVisible();
    await expect(page.getByText(t.dasha.unsettled, { exact: true })).toBeVisible();
    await expect(page.getByText(messages[lang].yogas.unsettled)).toBeVisible();
    await expect(page.getByText(messages[lang].ashtakavarga.unsettled)).toBeVisible();
    await expect(page.getByText(messages[lang].shadbala.unsettled)).toBeVisible();
    await expect(radio(page, t.north)).toHaveCount(0);
    await expect(page.locator("svg.kundli .kundli-lagna")).toHaveCount(0);
    await accessible(page);
  });

  test(`${lang}: mistakes in the birth details are explained`, async ({ page }) => {
    await page.goto(`/${lang}/features/kundli`);
    await fillDate(page, "31", "2", "1990");
    await fillTime(page, "6", "30", "am");
    const box = page.getByRole("combobox", { name: t.place });
    await box.fill("qqqqzzzz");
    await expect(page.getByRole("status").filter({ hasText: /\S/ })).toBeVisible();
    await submit(page);
    await expect(page.getByText(errors.date_impossible)).toBeVisible();
    await fillDate(page, "28", "2", "1990");
    await submit(page);
    await expect(page.getByText(errors.place_required)).toBeVisible();
    await box.fill("");
    await choosePlace(page, "Pune");
    await fillDate(page, "28", "2", "2099");
    await submit(page);
    await expect(page.getByText(errors.birth_in_future)).toBeVisible();
    await expect(result(page)).toHaveCount(0);
  });
}

test("a clock time that happened twice can be read either way", async ({ page }) => {
  const t = messages.en.kundli;
  await page.goto("/en/features/kundli");
  await page.getByLabel(t.day, { exact: true }).fill("25");
  await page.getByLabel(t.month, { exact: true }).selectOption("10");
  await page.getByLabel(t.year, { exact: true }).fill("2020");
  await page.getByLabel(t.hour, { exact: true }).fill("1");
  await page.getByLabel(t.minute, { exact: true }).fill("30");
  await page.getByLabel(t.period, { exact: true }).selectOption("am");
  await page.getByRole("combobox", { name: t.place }).pressSequentially("London");
  await page.locator("[role=option]").first().click();
  await page.getByRole("button", { name: t.submit }).click();
  await expect(page.getByText("01:00", { exact: true })).toBeVisible(); // summer time
  await page.getByRole("button", { name: t.useSecond }).click();
  await expect(page.getByText("00:00", { exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: t.useSecond })).toHaveCount(0);
});
