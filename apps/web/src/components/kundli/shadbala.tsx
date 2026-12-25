"use client";

import { useFormatter, useTranslations } from "next-intl";
import { PLANETS, STRENGTHS, type Chart, type Planet, type Seven } from "@/lib/api";

const SEVEN = PLANETS.filter((p: Planet): p is Seven => p !== "rahu" && p !== "ketu");

/** Strengths as the engine measured them. Nothing is worked out here. */
export function ShadbalaTable({ chart }: { chart: Chart }) {
  const t = useTranslations("shadbala");
  const tKundli = useTranslations("kundli");
  const format = useFormatter();
  const number = (value: number) => format.number(value, { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  const found = chart.shadbala;

  return (
    <section className="max-w-[60rem]">
      <h2 id="shadbala">{t("title")}</h2>
      {found ? (
        <>
          <p className="mt-2 max-w-[70ch]">{t("intro")}</p>
          {!found.certain && <p className="note mt-3 max-w-[70ch] px-4 py-3">{t("rough")}</p>}
          <div className="relative mt-4 overflow-x-auto" role="region" aria-labelledby="shadbala" tabIndex={0}>
            <table className="positions tabular-nums">
              <thead>
                <tr>
                  <th scope="col">{t("planet")}</th>
                  <th scope="col">{t("total")}</th>
                  <th scope="col">{t("needed")}</th>
                  <th scope="col">{t("strong")}</th>
                  {STRENGTHS.map((part) => (
                    <th key={part} scope="col">
                      {t(part)}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {SEVEN.map((planet) => {
                  const strength = found.planets[planet];
                  return (
                    <tr key={planet}>
                      <th scope="row">{tKundli(`planets.${planet}`)}</th>
                      <td className="font-bold">{number(strength.total)}</td>
                      <td>{strength.needed}</td>
                      <td>{t(strength.strong ? "yes" : "no")}</td>
                      {STRENGTHS.map((part) => (
                        <td key={part}>{number(strength[part])}</td>
                      ))}
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <p className="mt-4 max-w-[70ch] text-sm text-soft">{t("source")}</p>
          <p className="mt-1 text-sm text-soft">{t("review")}</p>
        </>
      ) : (
        <p className="mt-2 max-w-[70ch]">{t("unsettled")}</p>
      )}
    </section>
  );
}
