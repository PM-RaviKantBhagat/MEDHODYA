"use client";

import { useTranslations } from "next-intl";
import { Graha } from "@/components/sky/graha";
import type { Chart, Yoga } from "@/lib/api";

// The scan is unclear where the book gives their meaning (docs/RULE_SOURCES.md).
const UNREAD = ["veshi", "voshi", "ubhayachari"] as const;
type Unread = (typeof UNREAD)[number];
export const isRead = (name: Yoga["name"]): name is Exclude<Yoga["name"], Unread> => !(UNREAD as readonly string[]).includes(name);

/** Yogas as the engine found them. Nothing is worked out here. Mangal Dosha is answered either way. */
export function YogaList({ chart }: { chart: Chart }) {
  const t = useTranslations("yogas");
  const tKundli = useTranslations("kundli");
  const found = chart.yogas?.found ?? [];
  const mangal = found.find((y) => y.name === "mangal_dosha");

  function entry(yoga: Yoga) {
    return (
      <li key={yoga.name} className="grid gap-x-8 gap-y-2 py-6 sm:grid-cols-[13rem_1fr]">
        <div>
          <h3 className="text-xl">{t(`list.${yoga.name}.name`)}</h3>
          <p className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1">
            {yoga.planets.length === 0
              ? t("all")
              : yoga.planets.map((planet) => (
                  <span key={planet} className="inline-flex items-center gap-1.5 [&>svg]:size-7">
                    <Graha planet={planet} />
                    {tKundli(`planets.${planet}`)}
                  </span>
                ))}
          </p>
          {!yoga.certain && <p className="mt-1 text-sm text-rose">{t("maybe")}</p>}
        </div>
        <div className="flex max-w-[60ch] flex-col gap-2">
          <p>{t(`list.${yoga.name}.rule`)}</p>
          {yoga.approved && isRead(yoga.name) && <p>{t("bookSays", { says: t(`list.${yoga.name}.says`) })}</p>}
          {yoga.exceptions.map((exception) => (
            <p key={exception} className="note px-4 py-3">
              {t(`exceptions.${exception}`)}
            </p>
          ))}
          <p className="text-sm text-soft">{t(`list.${yoga.name}.source`)}</p>
        </div>
      </li>
    );
  }

  return (
    <section className="max-w-[60rem]">
      <h2>{t("title")}</h2>
      {chart.yogas ? (
        <>
          <p className="mt-2 max-w-[70ch]">{t("intro")}</p>
          <ul className="mt-4 divide-y divide-line border-y border-line">
            {found.filter((yoga) => yoga !== mangal).map(entry)}
            {mangal ? (
              entry(mangal)
            ) : (
              <li className="grid gap-x-8 gap-y-2 py-6 sm:grid-cols-[13rem_1fr]">
                <h3 className="text-xl">{t("list.mangal_dosha.name")}</h3>
                <p className="max-w-[60ch]">{t("mangalNone")}</p>
              </li>
            )}
          </ul>
          <div className="mt-5 flex max-w-[70ch] flex-col gap-2">
            {mangal && <p>{t("mangalCare")}</p>}
            <p>{t("missing")}</p>
            <p className="text-sm text-soft">{t("review")}</p>
          </div>
        </>
      ) : (
        <p className="mt-2">{t("unsettled")}</p>
      )}
    </section>
  );
}
