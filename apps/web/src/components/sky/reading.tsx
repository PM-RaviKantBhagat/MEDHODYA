"use client";

import { useTranslations } from "next-intl";
import { PLANETS, type Chart } from "@/lib/api";
import { Graha } from "./graha";
import { isUp, moonAhead, type Picked } from "./wheel";

export function degrees(value: number): string {
  const minutes = Math.floor(value * 60);
  return `${Math.floor(minutes / 60)}°${String(minutes % 60).padStart(2, "0")}′`;
}

/** What the engine found for one planet, and buttons for the others. */
export function Reading({ chart, picked, onPick }: { chart: Chart; picked: Picked; onPick: (planet: Picked) => void }) {
  const t = useTranslations();
  const signs = t.raw("kundli.signs") as string[];
  const nakshatras = t.raw("kundli.nakshatras") as string[];
  const position = picked === "lagna" ? chart.ascendant : chart.planets[picked];
  if (!position) return null;
  const up = picked === "lagna" ? null : isUp(chart, picked);
  const name = picked === "lagna" ? t("kundli.lagna") : t(`kundli.planets.${picked}`);
  const unsettled = t("kundli.manyPossible");
  const node = picked === "rahu" || picked === "ketu";
  const facts = [
    [t("kundli.degree"), position.degree === null ? unsettled : degrees(position.degree)],
    [
      t("kundli.nakshatra"),
      position.nakshatra === null
        ? unsettled
        : position.pada === null
          ? nakshatras[position.nakshatra - 1]
          : t("kundli.nakshatraPada", { nakshatra: nakshatras[position.nakshatra - 1] ?? "", pada: position.pada }),
    ],
    ...(chart.ascendant ? [[t("kundli.house"), picked === "lagna" ? "1" : String(position.house ?? unsettled)]] : []),
  ];
  return (
    <div className="reading">
      <div className="reading-now" aria-live="polite">
        <div key={picked} className="reading-body">
          {picked === "lagna" ? <span className="reading-lagna" aria-hidden="true" /> : <Graha planet={picked} moonAhead={moonAhead(chart)} />}
          <div>
            <p className="reading-name">
              {name}
              {position.retrograde && !node && <span>{t("kundli.retrograde")}</span>}
            </p>
            <p className="reading-sign">{position.sign === null ? unsettled : signs[position.sign - 1]}</p>
          </div>
        </div>
        <dl>
          {facts.map(([term, fact]) => (
            <div key={term}>
              <dt>{term}</dt>
              <dd>{fact}</dd>
            </div>
          ))}
        </dl>
        {up !== null && <p className="reading-up">{t(up ? "sky.above" : "sky.below")}</p>}
      </div>
      <div className="reading-pick" role="group" aria-label={t("sky.pick")}>
        {([...(chart.ascendant ? ["lagna" as const] : []), ...PLANETS] as Picked[]).map((p) => (
          <button key={p} type="button" aria-pressed={p === picked} onClick={() => onPick(p)}>
            {p === "lagna" ? t("kundli.lagna") : t(`kundli.planets.${p}`)}
          </button>
        ))}
      </div>
    </div>
  );
}
