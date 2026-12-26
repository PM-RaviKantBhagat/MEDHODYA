"use client";

import { useTranslations } from "next-intl";
import { useState } from "react";
import { Readings } from "@/components/readings/readings";
import { SummaryLink } from "@/components/readings/summary";
import { BirthReport, PeriodList } from "@/components/reports/birth-report";
import { api, type Birth, type ReadingReport } from "@/lib/api";
import { LifeSummary } from "./life-summary";

export function LifeJourneyView() {
  const t = useTranslations();
  // Kept with its birth, so that a summary never outlives the chart it belongs to.
  const [read, setRead] = useState<{ birth: Birth; report: ReadingReport } | null>(null);
  return (
    <BirthReport
      title={t("features.life-journey.name")}
      intro={t("reports.lifeJourney.intro")}
      submit={t("reports.lifeJourney.submit")}
      load={api.lifeJourney}
    >
      {({ timelines }, birth) => {
        const report = read?.birth === birth && !read.report.withheld ? read.report : null;
        return (
          <>
            {report && <SummaryLink />}
            <Readings
              birth={birth}
              title={t("readings.life.title")}
              intro={t("readings.life.intro")}
              periods="all"
              onReport={(report) => setRead({ birth, report })}
            />
            {timelines.length === 0 && <p className="note max-w-[60ch] px-4 py-3">{t("reports.needsTime")}</p>}
            {timelines.map(({ direction, years, periods }) => (
              <section key={direction + years}>
                <h2>{t(`reports.lifeJourney.${direction}`, { years })}</h2>
                <PeriodList periods={periods} timezone={birth.timezone} />
              </section>
            ))}
            {report && <LifeSummary report={report} timezone={birth.timezone} />}
            <div className="flex max-w-[70ch] flex-col gap-3">
              <p>{t("reports.lifeJourney.note")}</p>
              <p className="text-sm text-soft">{t("reports.lifeJourney.privacy")}</p>
              <p className="text-sm text-soft">{t("kundli.dasha.review")}</p>
            </div>
          </>
        );
      }}
    </BirthReport>
  );
}
