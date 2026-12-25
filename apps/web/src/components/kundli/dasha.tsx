"use client";

import { useLocale, useTranslations } from "next-intl";
import { useState } from "react";
import { Graha } from "@/components/sky/graha";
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
      <ul className={level === 0 ? "dasha" : "mb-4 ml-5 border-l-2 border-line pl-4 sm:ml-9"}>
        {periods.map((period) => {
          const current = running(period);
          const line = (
            <>
              {level === 0 && <Graha planet={period.lord} />}
              <span className="font-semibold">
                {t(`planets.${period.lord}`)} <span className="sr-only">{levels[level]}</span>
              </span>
              <span>
                {Date.parse(period.start) < born
                  ? t("dasha.atBirth", { end: date(period.end) })
                  : t("dasha.dates", { start: date(period.start), end: date(period.end) })}
              </span>
              {current && <span className="inline-block font-semibold rounded-full bg-haldi px-3 pt-0.5 text-sm text-ink">{t("dasha.now")}</span>}
            </>
          );
          return (
            <li key={period.start} data-now={current || undefined}>
              {period.periods.length > 0 ? (
                <details open={current && level === 0}>
                  <summary className="dasha-line">{line}</summary>
                  {list(period.periods, level + 1)}
                </details>
              ) : (
                <div className="dasha-line">{line}</div>
              )}
            </li>
          );
        })}
      </ul>
    );
  }

  return (
    <section className="max-w-[52rem]">
      <h2>{t("dasha.title")}</h2>
      {dasha ? (
        <>
          <p className="mt-2">{t("dasha.intro")}</p>
          <p className="mt-2">
            {dasha.shift_days > 0 ? t("dasha.shift", { days: Math.ceil(dasha.shift_days) }) : t("dasha.minute")}
          </p>
          {/* The same periods as a strip, each as long as its share of the years. */}
          <div className="dasha-strip" aria-hidden="true">
            {dasha.periods.map((p) => (
              <span
                key={p.start}
                className={`dasha-${p.lord}`}
                data-now={running(p) || undefined}
                style={{ flexGrow: Math.max(1, Math.round((Date.parse(p.end) - Math.max(born, Date.parse(p.start))) / 86_400_000)) }}
              >
                <Graha planet={p.lord} />
              </span>
            ))}
          </div>
          {list(dasha.periods, 0)}
          <p className="mt-4 text-sm text-soft">{t("dasha.review")}</p>
        </>
      ) : (
        <p className="mt-2">{t(chart.has_birth_time ? "dasha.unsettledRough" : "dasha.unsettled")}</p>
      )}
    </section>
  );
}
