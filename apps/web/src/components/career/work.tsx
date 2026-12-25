"use client";

import { useTranslations } from "next-intl";
import { Graha } from "@/components/sky/graha";
import type { Career, WorkSource } from "@/lib/api";

/** Brihat Jataka chapter 10, as the engine applied it. Nothing is worked out here. */
export function Work({ work, withheld }: { work: Career["work"]; withheld: boolean }) {
  const t = useTranslations("reports.career.book");
  const tKundli = useTranslations("kundli");

  function entry({ kind, counted_from, planet, standing, sun_exalted, certain }: WorkSource) {
    return (
      <li key={kind + counted_from + planet + standing} className="grid gap-x-8 gap-y-2 py-6 sm:grid-cols-[13rem_1fr]">
        <div>
          <h3 className="flex items-center gap-2 text-xl [&>svg]:size-8">
            <Graha planet={planet} />
            {tKundli(`planets.${planet}`)}
          </h3>
          <p className="mt-1 text-sm text-soft">{t(kind, { from: t(`from.${counted_from}`) })}</p>
          {!certain && <p className="mt-1 text-sm text-rose">{t("maybe")}</p>}
        </div>
        <div className="flex max-w-[60ch] flex-col gap-2">
          <p>{t("bookSays", { says: t(kind === "tenth" ? `person.${planet}` : `trade.${planet}`) })}</p>
          {standing !== "neutral" && <p>{t(`standing.${standing}`)}</p>}
          {sun_exalted && <p>{t("sunExalted")}</p>}
        </div>
      </li>
    );
  }

  return (
    <section className="max-w-[60rem]">
      <h2>{t("title")}</h2>
      {work ? (
        <>
          <p className="mt-2 max-w-[70ch]">{t("intro")}</p>
          <ul className="mt-4 divide-y divide-line border-y border-line">{work.sources.map(entry)}</ul>
          <div className="mt-5 flex max-w-[70ch] flex-col gap-2">
            {work.many_ways && <p>{t("manyWays")}</p>}
            <p className="note px-4 py-3">{t("care")}</p>
            <p className="text-sm text-soft">{t("source")}</p>
            <p className="text-sm text-soft">{t("review")}</p>
          </div>
        </>
      ) : (
        <div className="mt-2 flex max-w-[70ch] flex-col gap-2">
          <p>{t(withheld ? "withheld" : "unsettled")}</p>
          {withheld && <p className="text-sm text-soft">{t("source")}</p>}
        </div>
      )}
    </section>
  );
}
