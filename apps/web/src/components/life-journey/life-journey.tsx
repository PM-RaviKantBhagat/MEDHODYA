"use client";

import { useTranslations } from "next-intl";
import { Readings } from "@/components/readings/readings";
import { BirthReport, PeriodList } from "@/components/reports/birth-report";
import { api } from "@/lib/api";

export function LifeJourneyView() {
  const t = useTranslations();
  return (
    <BirthReport
      title={t("features.life-journey.name")}
      intro={t("reports.lifeJourney.intro")}
      submit={t("reports.lifeJourney.submit")}
      load={api.lifeJourney}
    >
      {({ timelines }, birth) => (
        <>
          <Readings birth={birth} title={t("readings.life.title")} intro={t("readings.life.intro")} periods="all" />
          {timelines.length === 0 && <p className="note max-w-[60ch] px-4 py-3">{t("reports.needsTime")}</p>}
          {timelines.map(({ direction, years, periods }) => (
            <section key={direction + years}>
              <h2>{t(`reports.lifeJourney.${direction}`, { years })}</h2>
              <PeriodList periods={periods} timezone={birth.timezone} />
            </section>
          ))}
          <div className="flex max-w-[70ch] flex-col gap-3">
            <p>{t("reports.lifeJourney.note")}</p>
            <p className="text-sm text-soft">{t("reports.lifeJourney.privacy")}</p>
            <p className="text-sm text-soft">{t("kundli.dasha.review")}</p>
          </div>
        </>
      )}
    </BirthReport>
  );
}
