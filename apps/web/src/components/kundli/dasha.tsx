"use client";

import { useLocale, useTranslations } from "next-intl";
import { useState } from "react";
import type { Chart, Period } from "@/lib/api";

/** Vimshottari periods, each opening to its parts. All dates come from the API; nothing is worked out here. */
export function DashaPeriods({ chart, timezone }: { chart: Chart; timezone: string }) {
  const t = useTranslations("kundli");
  const locale = useLocale();
  const [now] = useState(() => Date.now());
  const { dasha } = chart;
  const levels = t.raw("dasha.levels") as string[];
  const format = new Intl.DateTimeFormat(`${locale}-IN`, { timeZone: timezone, day: "numeric", month: "short", year: "numeric" });
  const date = (iso: string) => format.format(new Date(iso));
  const born = Date.parse(chart.utc);
  const running = (p: Period) => Date.parse(p.start) <= now && now < Date.parse(p.end);

  function list(periods: Period[], level: number) {
    return (
      <ul className={level === 0 ? "mt-4 border-t border-line" : "mb-3 ml-4 border-l border-line pl-4"}>
        {periods.map((period) => {
          const current = running(period);
          const line = (
            <span className="inline-flex flex-wrap items-baseline gap-x-3">
              <span className="font-semibold">
                {t(`planets.${period.lord}`)} <span className="sr-only">{levels[level]}</span>
              </span>
              <span>
                {Date.parse(period.start) < born
                  ? t("dasha.atBirth", { end: date(period.end) })
                  : t("dasha.dates", { start: date(period.start), end: date(period.end) })}
              </span>
              {current && <span className="font-semibold text-rani-deep">{t("dasha.now")}</span>}
            </span>
          );
          return (
            <li key={period.start} className={level === 0 ? "border-b border-line" : undefined}>
              {period.periods.length > 0 ? (
                <details open={current && level === 0}>
                  <summary className="min-h-11 cursor-pointer py-2">{line}</summary>
                  {list(period.periods, level + 1)}
                </details>
              ) : (
                <div className="py-1">{line}</div>
              )}
            </li>
          );
        })}
      </ul>
    );
  }

  return (
    <section className="max-w-[44rem]">
      <h2>{t("dasha.title")}</h2>
      {dasha ? (
        <>
          <p className="mt-2">{t("dasha.intro")}</p>
          <p className="mt-2">
            {dasha.shift_days > 0 ? t("dasha.shift", { days: Math.ceil(dasha.shift_days) }) : t("dasha.minute")}
          </p>
          {list(dasha.periods, 0)}
          <p className="mt-4 text-sm text-ink-soft">{t("dasha.review")}</p>
        </>
      ) : (
        <p className="mt-2">{t(chart.has_birth_time ? "dasha.unsettledRough" : "dasha.unsettled")}</p>
      )}
    </section>
  );
}
