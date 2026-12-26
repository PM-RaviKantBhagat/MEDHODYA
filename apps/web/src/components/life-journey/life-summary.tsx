"use client";

import { useTranslations } from "next-intl";
import { AreaParagraphs, certain, PeriodSections, Summary, SummarySection, useSentences } from "@/components/readings/summary";
import { AREAS, type ReadingReport } from "@/lib/api";

const PARTS = AREAS.filter((area) => area !== "nature");

/** The readings above as one text, to read from start to end. */
export function LifeSummary({ report, timezone }: { report: ReadingReport; timezone: string }) {
  const t = useTranslations("reports.lifeJourney.summary");
  const tSummary = useTranslations("summary");
  const tKundli = useTranslations("kundli");
  const sentences = useSentences();
  const signs = tKundli.raw("signs") as string[];
  const stars = tKundli.raw("nakshatras") as string[];
  const all = certain(report);
  const number = (kind: "rising" | "star") => report.passages.find((p) => p.certain && p.kind === kind)?.number;
  const [lagna, star] = [number("rising"), number("star")];
  const you = [
    ...(lagna ? [tSummary("rising", { sign: signs[lagna - 1] ?? "" })] : []),
    ...(star ? [tSummary("star", { star: stars[star - 1] ?? "" })] : []),
    ...sentences(all.filter((p) => p.area === "nature")),
  ];

  return (
    <Summary report={report} title={t("title")} intro={t("intro")} end={report.periods.length > 0 ? t("end") : tSummary("noPeriods")}>
      {you.length > 0 && (
        <SummarySection title={t("you")}>
          <p>{you.join(" ")}</p>
        </SummarySection>
      )}
      {all.some((p) => p.area !== "nature") && (
        <SummarySection title={t("parts")}>
          <AreaParagraphs report={report} areas={PARTS} />
        </SummarySection>
      )}
      <PeriodSections report={report} timezone={timezone} past />
    </Summary>
  );
}
