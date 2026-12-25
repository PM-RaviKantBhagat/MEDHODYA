"use client";

import { useTranslations } from "next-intl";
import { PLANETS, type Chart, type Planet, type Seven } from "@/lib/api";

const SEVEN = PLANETS.filter((p: Planet): p is Seven => p !== "rahu" && p !== "ketu");

/** Points as the engine counted them. Nothing is worked out here. */
export function AshtakavargaTable({ chart }: { chart: Chart }) {
  const t = useTranslations("ashtakavarga");
  const tKundli = useTranslations("kundli");
  const signs = tKundli.raw("signs") as string[];
  const found = chart.ashtakavarga;

  return (
    <section className="max-w-[60rem]">
      <h2 id="ashtakavarga">{t("title")}</h2>
      {found ? (
        <>
          <p className="mt-2 max-w-[70ch]">{t("intro")}</p>
          <p className="mt-2 max-w-[70ch]">{t("totals")}</p>
          {!found.certain && <p className="note mt-3 max-w-[70ch] px-4 py-3">{t("short")}</p>}
          <div className="relative mt-4 overflow-x-auto" role="region" aria-labelledby="ashtakavarga" tabIndex={0}>
            <table className="positions tabular-nums">
              <thead>
                <tr>
                  <th scope="col">{t("sign")}</th>
                  {SEVEN.map((planet) => (
                    <th key={planet} scope="col">
                      {tKundli(`planets.${planet}`)}
                    </th>
                  ))}
                  <th scope="col">{t("total")}</th>
                </tr>
              </thead>
              <tbody>
                {signs.map((sign, i) => (
                  <tr key={sign}>
                    <th scope="row">{sign}</th>
                    {SEVEN.map((planet) => (
                      <td key={planet} className={found.points[planet][i]! > 4 ? "font-bold" : ""}>
                        {found.points[planet][i]}
                      </td>
                    ))}
                    <td>{found.totals[i]}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="mt-4 max-w-[70ch] text-sm text-soft">{t("source")}</p>
          <p className="mt-1 text-sm text-soft">{t("review")}</p>
        </>
      ) : (
        <p className="mt-2">{t("unsettled")}</p>
      )}
    </section>
  );
}
