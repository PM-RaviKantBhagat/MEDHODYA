"use client";

import { useLocale, useTranslations } from "next-intl";
import { weigh, type Said } from "@/components/readings/readings";
import { certain, Named, Summary, SummarySection, useSentences } from "@/components/readings/summary";
import { Link } from "@/i18n/navigation";
import { AREAS, PLANETS, type Chart, type Planet, type Position, type ReadingReport } from "@/lib/api";
import { isRead } from "./yogas";

const HOUSES = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12] as const;

/** A value that holds for the whole time range given, or null. */
const settled = (p: Position | null, field: "sign" | "house" | "nakshatra") => (p && !p.varies[field] ? p[field] : null);

/** The houses a planet rules. Rahu and Ketu rule none: the report gives the house they stand in. */
const ruled = (report: ReadingReport, p: Planet) => (p === "rahu" || p === "ketu" ? [] : (report.rulers[p]?.houses ?? []));

/** A house in sentences: its sign, its lord, the planets in it. Empty when the Lagna is not settled. */
export function useHouse(chart: Chart, report: ReadingReport) {
  const t = useTranslations("kundliSummary");
  const tKundli = useTranslations("kundli");
  const tReadings = useTranslations("readings");
  const sentences = useSentences();
  const and = new Intl.ListFormat(useLocale(), { type: "conjunction" });
  const planet = (p: Planet) => tKundli(`planets.${p}`);
  const first = settled(chart.ascendant, "sign");

  return (house: number): string[] => {
    if (!first) return [];
    const sign = (tKundli.raw("signs") as string[])[(first + house - 2) % 12] ?? "";
    const about = (tReadings.raw("houses") as string[])[house - 1] ?? "";
    const lord = PLANETS.find((p) => ruled(report, p).includes(house));
    const stands = lord && settled(chart.planets[lord], "house");
    const inside = PLANETS.filter((p) => settled(chart.planets[p], "house") === house);
    const open = PLANETS.some((p) => !settled(chart.planets[p], "house"));
    return [
      t("house", { sign, about }),
      ...(stands ? [t("lord", { planet: planet(lord), house: stands })] : []),
      ...(inside.length > 0 ? [t("inside", { count: inside.length, planets: and.format(inside.map(planet)) })] : open ? [] : [t("empty")]),
      ...(house === 7 ? sentences(certain(report).filter((p) => p.from.kind === "seventh")) : []),
    ];
  };
}

/** The whole chart as one text: positions as the engine gave them, and approved statements of the book. */
export function KundliSummary({ chart, report, timezone }: { chart: Chart; report: ReadingReport; timezone: string }) {
  const t = useTranslations("kundliSummary");
  const tSummary = useTranslations("summary");
  const tKundli = useTranslations("kundli");
  const tReadings = useTranslations("readings");
  const tYogas = useTranslations("yogas");
  const sentences = useSentences();
  const locale = useLocale();
  const inHouse = useHouse(chart, report);
  const houses = tReadings.raw("houses") as string[];
  const sign = (n: number) => (tKundli.raw("signs") as string[])[n - 1] ?? "";
  const star = (n: number) => (tKundli.raw("nakshatras") as string[])[n - 1] ?? "";
  const and = new Intl.ListFormat(locale, { type: "conjunction" });
  const day = new Intl.DateTimeFormat(`${locale}-IN`, { timeZone: timezone, dateStyle: "long" });
  const planet = (p: Planet) => tKundli(`planets.${p}`);
  const planets = (list: readonly Planet[]) => and.format(list.map(planet));

  const all = certain(report);
  const of = (...kinds: Said["from"]["kind"][]) => all.filter((p) => kinds.includes(p.from.kind));
  const lagna = settled(chart.ascendant, "sign");
  const { moon } = chart.planets;
  const [moonSign, moonStar] = [settled(moon, "sign"), settled(moon, "nakshatra")];

  const opening = [
    lagna ? [tSummary("rising", { sign: sign(lagna) }), ...sentences(of("rising"))] : [t("noHouses")],
    [
      ...(moonSign ? [t("moon", { sign: sign(moonSign) })] : []),
      ...(moonStar ? [tSummary("star", { star: star(moonStar) }), ...sentences(of("star"))] : []),
      ...(moonSign && moonStar ? [] : [t("moonOpen")]),
    ],
  ];

  function about(p: Planet): string[] {
    const position = chart.planets[p];
    const [inSign, house, nakshatra] = [settled(position, "sign"), settled(position, "house"), settled(position, "nakshatra")];
    const node = p === "rahu" || p === "ketu";
    const said = [
      !inSign
        ? t("signOpen")
        : house
          ? t("signHouse", { sign: sign(inSign), house })
          : t("sign", { sign: sign(inSign) }),
    ];
    // The Moon's is told in the opening.
    if (nakshatra && p !== "moon") said.push(t("nakshatra", { star: star(nakshatra) }));
    if (position.retrograde && !node) said.push(t("retrograde"));
    const standing = report.passages.find((x) => x.certain && x.kind === "house" && x.planets[0] === p)?.standing;
    if (standing) said.push(report.hidden.includes(p) ? tReadings("hidden") : tReadings(`standing.${standing}`));
    const rules = ruled(report, p);
    if (rules.length > 0) said.push(t("rules", { count: rules.length, houses: and.format(rules.map(String)) }));
    const ruler = report.rulers[p];
    if (node && ruler && house) {
      said.push(tReadings("node", { planet: planet(p), house, about: houses[house - 1] ?? "" }));
      said.push(ruler.companions.length > 0 ? tReadings("nodeWith", { planets: planets(ruler.companions) }) : tReadings("nodeAlone"));
    }
    // What the book says of two planets together is told once, with the first of them.
    const words = sentences(of("sign", "house", "with").filter((x) => x.from.planets[0] === p));
    return words.length > 0 ? [...said, t("places"), ...words] : said;
  }

  const areas = AREAS.map((area) => ({ area, points: all.filter((p) => p.area === area && p.comes) }))
    .filter(({ points }) => points.length > 0)
    .map(({ area, points }) => {
      const { good, hard, lean } = weigh(points);
      const from = [
        ...(points.some((p) => p.from.kind === "rising") ? [tKundli("lagna")] : []),
        ...PLANETS.filter((p) => points.some((x) => x.from.kind === "star" ? p === "moon" : x.from.planets.includes(p))).map(planet),
        ...(points.some((p) => p.from.kind === "seventh") ? [tReadings("where.seventh")] : []),
      ];
      return { area, said: [tReadings(`lean.${lean}`), ...(good + hard > 0 ? [t("tally", { good, hard })] : []), t("from", { places: and.format(from) })] };
    });

  const yogas = chart.yogas?.found.filter((y) => y.certain) ?? [];

  const now = report.periods.find((p) => p.running);
  const sub = now?.periods.find((p) => p.running);
  const date = (at: string) => day.format(new Date(at));
  const period = now && [
    tSummary("runs", { planet: planet(now.lord), start: date(now.start), end: date(now.end) }),
    ...[now, ...(sub ? [sub] : [])].flatMap((p) => {
      const ruler = report.rulers[p.lord];
      return [
        ...(p === sub ? [tSummary("subNow", { planet: planet(p.lord), end: date(p.end) })] : []),
        ...(ruler?.kind && ruler.kind !== "open" && ruler.kind_certain ? [tSummary(`kind.${ruler.kind}`, { planet: planet(p.lord) })] : []),
        ...(ruler?.tone
          ? [tSummary(`rules.${ruler.tone}`, { planet: planet(p.lord), count: ruler.houses.length, houses: and.format(ruler.houses.map(String)) })]
          : []),
      ];
    }),
  ];

  return (
    <Summary report={report} title={t("title")} intro={t("intro")} end={t("end")}>
      <SummarySection title={t("lagnaMoon")}>
        {opening.map((said, i) => (
          <p key={i}>{said.join(" ")}</p>
        ))}
      </SummarySection>
      <SummarySection title={t("planets")}>
        {PLANETS.map((p) => (
          <Named key={p} name={planet(p)} said={about(p)} />
        ))}
      </SummarySection>
      {lagna && (
        <SummarySection title={t("houses")}>
          {HOUSES.map((house) => (
            <Named key={house} name={t("number", { house })} said={inHouse(house)} />
          ))}
        </SummarySection>
      )}
      {areas.length > 0 && (
        <SummarySection title={t("areas")}>
          {areas.map(({ area, said }) => (
            <Named key={area} name={tReadings(`areas.${area}`)} said={said} />
          ))}
        </SummarySection>
      )}
      {chart.yogas && (
        <SummarySection title={t("yogas")}>
          {yogas.length === 0 && <p>{t("yogaNone")}</p>}
          {yogas.map(({ name, approved, exceptions }) => (
            <Named
              key={name}
              name={tYogas(`list.${name}.name`)}
              said={[
                tYogas(`list.${name}.rule`),
                ...(approved && isRead(name) ? [tYogas("bookSays", { says: tYogas(`list.${name}.says`) })] : []),
                ...exceptions.map((exception) => tYogas(`exceptions.${exception}`)),
                ...(name === "mangal_dosha" ? [tYogas("mangalCare")] : []),
              ]}
            />
          ))}
        </SummarySection>
      )}
      {period && (
        <SummarySection title={tSummary("now")}>
          <p>{period.join(" ")}</p>
          <p>
            <Link href="/features/life-journey" className="link">
              {t("more")}
            </Link>
          </p>
        </SummarySection>
      )}
    </Summary>
  );
}
