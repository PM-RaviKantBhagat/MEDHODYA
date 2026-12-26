"use client";

import { useTranslations } from "next-intl";
import { useHouse } from "@/components/kundli/kundli-summary";
import { AreaParagraphs, certain, Named, PeriodSections, Summary, SummarySection } from "@/components/readings/summary";
import type { Area, Career, ReadingReport } from "@/lib/api";

/** Work and knowledge, wealth, gain: the houses the book links with work and money (Brihat Jataka 1.15). */
const HOUSES = [10, 2, 11] as const;

/** The results above as one text. Chapter 10 comes as the engine applied it, the rest from approved statements. */
export function CareerSummary({ career, report, areas, timezone }: {
  career: Career;
  report: ReadingReport;
  areas: readonly Area[];
  timezone: string;
}) {
  const t = useTranslations("reports.career.summary");
  const tBook = useTranslations("reports.career.book");
  const tKundli = useTranslations("kundli");
  const tHouse = useTranslations("kundliSummary");
  const tSummary = useTranslations("summary");
  const inHouse = useHouse(career.chart, report);
  const sources = career.work?.sources.filter((source) => source.certain) ?? [];
  const houses = HOUSES.map((house) => ({ house, said: inHouse(house) })).filter(({ said }) => said.length > 0);

  return (
    <Summary report={report} title={t("title")} intro={t("intro")} end={t("end")}>
      {(sources.length > 0 || career.work?.many_ways) && (
        <SummarySection title={t("work")}>
          {sources.map(({ kind, counted_from, planet, standing, sun_exalted }) => (
            <p key={kind + counted_from + planet + standing}>
              {[
                t(kind, { planet: tKundli(`planets.${planet}`), from: tBook(`from.${counted_from}`) }),
                tBook("bookSays", { says: tBook(kind === "tenth" ? `person.${planet}` : `trade.${planet}`) }),
                ...(standing !== "neutral" ? [tBook(`standing.${standing}`)] : []),
                ...(sun_exalted ? [tBook("sunExalted")] : []),
              ].join(" ")}
            </p>
          ))}
          {career.work?.many_ways && <p>{tBook("manyWays")}</p>}
        </SummarySection>
      )}
      {houses.length > 0 && (
        <SummarySection title={t("houses")}>
          {houses.map(({ house, said }) => (
            <Named key={house} name={tHouse("number", { house })} said={said} />
          ))}
        </SummarySection>
      )}
      {certain(report).some((p) => areas.includes(p.area)) && (
        <SummarySection title={t("areas")}>
          <AreaParagraphs report={report} areas={areas} />
        </SummarySection>
      )}
      <PeriodSections report={report} timezone={timezone} areas={areas} trades={!career.work_withheld} />
      {report.periods.length === 0 && <p>{tSummary("noPeriods")}</p>}
    </Summary>
  );
}
