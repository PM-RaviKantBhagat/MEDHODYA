"use client";

import { useLocale, useTranslations } from "next-intl";
import type { ReactNode } from "react";
import { AREAS, type Area, type Planet, type ReadingPeriod, type ReadingPoint, type ReadingReport, type Seven } from "@/lib/api";
import { periodPoints, weigh, type Said } from "./readings";

const SUMMARY = "summary";

/** Statements of the book as sentences: "In favour, the book names: …" The same words from several places are said once. */
export function useSentences() {
  const t = useTranslations("readings");
  const tSummary = useTranslations("summary");

  function amount({ from }: Said, mark: ReadingPoint["mark"]): string | null {
    const share = mark === "plain" ? null : from[mark];
    return share && share !== "as_given" && share !== "full" ? t(`share.${share}`) : null;
  }
  return (points: Said[]): string[] =>
    (["good", "hard", "plain"] as const).flatMap((mark) => {
      const items = new Map<string, string>();
      for (const p of points) {
        if (p.mark !== mark || !p.comes || !p.from.certain) continue;
        const share = amount(p, mark);
        // Said in full in one place, it needs no amount from another.
        if (!items.has(p.text) || !share) items.set(p.text, share ? `${p.text} (${share})` : p.text);
      }
      return items.size > 0 ? [tSummary(mark, { list: [...items.values()].join("; ") })] : [];
    });
}

/** Statements that hold for the whole time range given, each with its place in the chart. */
export const certain = (report: ReadingReport) =>
  report.passages.filter((p) => p.certain).flatMap((from) => from.points.map((point): Said => ({ ...point, from })));

export function SummaryLink() {
  const t = useTranslations("summary");
  return (
    <a href={`#${SUMMARY}`} className="link w-fit">
      {t("jump")}
    </a>
  );
}

/** One long text at the end of a page. It repeats approved statements and calculated facts, and adds none. */
export function Summary({ report, title, intro, end, children }: {
  report: ReadingReport;
  title: string;
  intro: string;
  end: string;
  children: ReactNode;
}) {
  const t = useTranslations("readings");
  const tSummary = useTranslations("summary");
  const tReport = useTranslations("report");
  return (
    <section id={SUMMARY} className="flex max-w-[70ch] scroll-mt-8 flex-col gap-10" data-summary>
      <div>
        <h2>{title}</h2>
        <p className="mt-2">{intro}</p>
        <p className="mt-2 text-sm text-soft">
          {tSummary("shares")} {report.passages.some((p) => !p.certain) && tSummary("certain")}
        </p>
      </div>
      {children}
      <div className="flex flex-col gap-3">
        <p className="note">{end}</p>
        <p className="text-sm text-soft">{t("care")}</p>
        <p className="text-sm text-soft">{tReport("reviewers")}</p>
      </div>
    </section>
  );
}

export function SummarySection({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section>
      <h3 className="text-2xl font-bold">{title}</h3>
      <div className="mt-3 flex flex-col gap-4">{children}</div>
    </section>
  );
}

/** A paragraph that opens with what it is about. */
export function Named({ name, said }: { name: string; said: string[] }) {
  return (
    <p>
      <strong>{name.concat(":")}</strong> {said.join(" ")}
    </p>
  );
}

/** Each part of life with the way the book leans on it, and why. */
export function AreaParagraphs({ report, areas }: { report: ReadingReport; areas: readonly Area[] }) {
  const t = useTranslations("readings");
  const sentences = useSentences();
  const all = certain(report);
  return areas.map((area) => {
    const points = all.filter((p) => p.area === area);
    const said = sentences(points);
    return said.length > 0 && <Named key={area} name={t(`areas.${area}`)} said={[t(`lean.${weigh(points).lean}`), ...said]} />;
  });
}

/** The periods as running text: those behind if wanted, the one now, and those up to ten years ahead. */
export function PeriodSections({ report, timezone, areas = AREAS, past = false, trades = false }: {
  report: ReadingReport;
  timezone: string;
  areas?: readonly Area[];
  past?: boolean;
  /** Name the kinds of work chapter 10 gives to each period's planet. */
  trades?: boolean;
}) {
  const t = useTranslations("summary");
  const tReadings = useTranslations("readings");
  const tKundli = useTranslations("kundli");
  const tWork = useTranslations("reports.career.book.trade");
  const sentences = useSentences();
  const locale = useLocale();
  const houses = tReadings.raw("houses") as string[];
  const day = new Intl.DateTimeFormat(`${locale}-IN`, { timeZone: timezone, dateStyle: "long" });
  const date = (at: string) => day.format(new Date(at));
  const and = new Intl.ListFormat(locale, { type: "conjunction" });
  const planet = (p: Planet) => tKundli(`planets.${p}`);
  const planets = (list: Planet[]) => and.format(list.map(planet));

  // Each planet is described once, in the first period where it matters.
  const told = new Set<Planet>();
  function about(lord: Planet, full: boolean): string[] {
    if (told.has(lord)) return [t("again", { planet: planet(lord) })];
    if (full) told.add(lord);
    const ruler = report.rulers[lord];
    if (!ruler) return [tReadings("noHouses")];
    const { lords, own, brings } = periodPoints(lord, report, areas);
    const said = trades && lord !== "rahu" && lord !== "ketu" ? [tReadings("trade", { planet: planet(lord), work: tWork(lord as Seven) })] : [];
    // "open" is told once, at the end.
    if (ruler.kind && ruler.kind !== "open" && ruler.kind_certain) said.push(t(`kind.${ruler.kind}`, { planet: planet(lord) }));
    said.push(...sentences(brings));
    if (ruler.tone) {
      said.push(t(`rules.${ruler.tone}`, { planet: planet(lord), count: ruler.houses.length, houses: and.format(ruler.houses.map(String)) }));
    } else if (ruler.kind === null && ruler.houses[0]) {
      const house = ruler.houses[0];
      said.push(tReadings("node", { planet: planet(lord), house, about: houses[house - 1] ?? "" }));
      said.push(ruler.companions.length > 0 ? tReadings("nodeWith", { planets: planets(ruler.companions) }) : tReadings("nodeAlone"));
    }
    const added = full ? sentences(own) : [];
    if (added.length > 0) said.push(t("places", { planet: planets(lords) }), ...added);
    return said;
  }

  const span = (p: ReadingPeriod) => ({ planet: planet(p.lord), start: date(p.start), end: date(p.end) });
  const now = report.periods.find((p) => p.running);
  const earlier = report.periods.filter((p) => !p.running && now && p.start < now.start);
  const later = report.periods.filter((p) => !p.running && now && p.start > now.start);
  const coming = [...(now?.periods ?? []), ...later.flatMap((p) => p.periods)].filter((p) => !p.running);
  const running = now?.periods.find((p) => p.running);

  // Built in reading order, because `told` fills up on the way.
  const before = (past ? earlier : []).map((p) => [t("was", span(p)), ...about(p.lord, true)]);
  const present = now ? [[t("runs", span(now)), ...about(now.lord, true)]] : [];
  if (running) present.push([t("subNow", span(running)), ...about(running.lord, true)]);
  const sub = (p: ReadingPeriod) => [t("sub", span(p)), ...about(p.lord, false)];
  const ahead = [
    ...(now?.periods ?? []).filter((p) => !p.running).map(sub),
    ...later.flatMap((p) => [[t("comes", span(p)), ...about(p.lord, true)], ...p.periods.map(sub)]),
  ];

  const lords = [...new Set(coming.map((p) => p.lord))];
  const kinds = { favourable: "good", demanding: "hard", mixed: "mixed", open: "open" } as const;
  const together = (Object.keys(kinds) as (keyof typeof kinds)[]).flatMap((name) => {
    const those = lords.filter((p) => report.rulers[p]?.kind === kinds[name] && report.rulers[p]?.kind_certain);
    return those.length > 0 ? [t(name, { planets: planets(those) })] : [];
  });
  if (together.length > 0 && lords.some((p) => p === "rahu" || p === "ketu")) together.push(t("nodes"));

  const sections = [
    [t("past"), before],
    [t("now"), present],
    [t("coming"), ahead],
    [t("whole"), together.length > 0 ? [together] : []],
  ] as const;
  return sections.map(
    ([title, paragraphs]) =>
      paragraphs.length > 0 && (
        <SummarySection key={title} title={title}>
          {paragraphs.map((said, i) => (
            <p key={i}>{said.join(" ")}</p>
          ))}
        </SummarySection>
      ),
  );
}
