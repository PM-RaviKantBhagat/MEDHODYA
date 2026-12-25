"use client";

import { useLocale, useTranslations } from "next-intl";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { BirthForm } from "@/components/kundli/birth-form";
import type { Entered } from "@/components/kundli/kundli";
import { usePlaceName } from "@/components/kundli/place-field";
import { Graha } from "@/components/sky/graha";
import { Scene } from "@/components/sky/scene";
import type { ReportPeriod } from "@/lib/api";
import type { Phase } from "@/lib/sky";
import { useAction } from "@/lib/use-action";

/** A page that asks for one birth and shows a report. Birth details live only in this component. */
export function BirthReport<Report>({ title, intro, submit, load, children }: {
  title: string;
  intro: string;
  submit: string;
  load: (birth: Entered["birth"]) => Promise<Report>;
  children: (report: Report, timezone: string) => ReactNode;
}) {
  const t = useTranslations("reports");
  const locale = useLocale();
  const placeName = usePlaceName();
  const action = useAction();
  const [shown, setShown] = useState<(Entered & { report: Report }) | null>(null);
  const [phase, setPhase] = useState<Phase | null>(null);
  const heading = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    if (shown) heading.current?.focus();
  }, [shown]);

  async function calculate(entered: Entered) {
    setShown({ ...entered, report: await load(entered.birth) });
    window.scrollTo({ top: 0, behavior: "instant" });
  }
  const born = (date: string) =>
    new Intl.DateTimeFormat(`${locale}-IN`, { timeZone: "UTC", dateStyle: "long" }).format(new Date(date));

  return (
    <>
      <div hidden={shown !== null}>
        <Scene phase={phase} instrument>
          <div className="page scene-title">
            <h1>{title}</h1>
            <p className="mt-3 max-w-[34ch] text-xl">{intro}</p>
          </div>
        </Scene>
        <div className="page pt-8">
          <div className="max-w-[44rem]">
            <BirthForm action={action} onSubmit={calculate} onPhase={setPhase} submitLabel={submit} />
          </div>
        </div>
      </div>
      {shown && (
        <>
          <Scene phase={phase} instrument>
            <div className="page scene-title">
              <h1 ref={heading} tabIndex={-1}>{title}</h1>
              <p className="mt-3 text-xl">{t("for", { date: born(shown.birth.birth_date), place: placeName(shown.place) })}</p>
            </div>
          </Scene>
          <div className="page flex flex-col gap-12 pt-8">
            <button type="button" className="link w-fit" onClick={() => setShown(null)}>
              {t("change")}
            </button>
            {children(shown.report, shown.birth.timezone)}
          </div>
        </>
      )}
    </>
  );
}

/** Dasha periods as the API gave them. An Antardasha is set in under its Mahadasha. */
export function PeriodList({ periods, timezone }: { periods: ReportPeriod[]; timezone: string }) {
  const t = useTranslations("kundli");
  const tReports = useTranslations("reports");
  const locale = useLocale();
  const levels = t.raw("dasha.levels") as string[];
  const format = new Intl.DateTimeFormat(`${locale}-IN`, { timeZone: timezone, day: "numeric", month: "short", year: "numeric" });
  if (periods.length === 0) return <p className="mt-2">{tReports("none")}</p>;
  return (
    <ul className="mt-3 max-w-[44rem] divide-y divide-line border-y border-line">
      {periods.map((p) => (
        <li
          key={p.level + p.start}
          className={`flex flex-wrap items-center gap-x-3 gap-y-1 py-2 [&>svg]:size-7 ${p.level === "Mahadasha" ? "" : "pl-8 sm:pl-12"}`}
        >
          <Graha planet={p.lord} />
          <span className={p.level === "Mahadasha" ? "font-semibold" : ""}>
            {t(`planets.${p.lord}`)} <span className="text-sm font-normal text-soft">{levels[p.level === "Mahadasha" ? 0 : 1]}</span>
          </span>
          <span className="sm:ml-auto">
            {t("dasha.dates", { start: format.format(new Date(p.start)), end: format.format(new Date(p.end)) })}
          </span>
        </li>
      ))}
    </ul>
  );
}
