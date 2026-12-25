"use client";

import { useTranslations } from "next-intl";
import { ResultExplainer } from "@/components/explanation/result-explainer";
import { Readings } from "@/components/readings/readings";
import { BirthReport, PeriodList } from "@/components/reports/birth-report";
import { api, PLANETS } from "@/lib/api";
import { Work } from "./work";

export function CareerAnalysis() {
  const t = useTranslations();
  const signs = t.raw("kundli.signs") as string[];
  const sign = (n: number | null) => (n === null ? t("reports.career.unsettled") : signs[n - 1]); // signs are numbered from 1
  return (
    <BirthReport
      title={t("features.career.name")}
      intro={t("reports.career.intro")}
      submit={t("reports.career.submit")}
      load={api.career}
    >
      {({ chart, work, work_withheld, forecasts }, birth) => (
        <>
          <Work work={work} withheld={work_withheld} />
          <Readings
            birth={birth}
            title={t("readings.career.title")}
            intro={t("readings.career.intro")}
            areas={["work", "money", "name", "learning"]}
            periods="all"
            trades
          />
          <section>
            <h2>{t("reports.career.positions")}</h2>
            <p className="mt-2 max-w-[70ch]">{t("reports.career.note")}</p>
            <div className="relative mt-4 overflow-x-auto" tabIndex={0} role="region" aria-label={t("reports.career.positions")}>
              <table className="positions">
                <thead>
                  <tr>
                    {(["planet", "d1", "house", "d10"] as const).map((name) => (
                      <th key={name} scope="col">{t(`reports.career.${name}`)}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {PLANETS.map((name) => {
                    const p = chart.planets[name];
                    return (
                      <tr key={name}>
                        <th scope="row">{t(`kundli.planets.${name}`)}</th>
                        <td>{sign(p.sign)}</td>
                        <td>{p.house ?? t("reports.career.unsettled")}</td>
                        <td>{sign(p.d10)}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </section>
          {forecasts.length === 0 && <p className="note max-w-[60ch] px-4 py-3">{t("reports.needsTime")}</p>}
          {forecasts.map(({ years, periods }) => (
            <section key={years}>
              <h2>{t("reports.career.periods", { years })}</h2>
              <PeriodList periods={periods} timezone={birth.timezone} />
            </section>
          ))}
          <ResultExplainer topic="career" />
        </>
      )}
    </BirthReport>
  );
}
