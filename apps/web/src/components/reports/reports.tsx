"use client";

import { useLocale, useTranslations } from "next-intl";
import { useEffect, useRef, useState } from "react";
import { ConnectChart, useBirthLine } from "@/components/companion/connect-chart";
import { Problem } from "@/components/form";
import { BirthForm } from "@/components/kundli/birth-form";
import { Scene } from "@/components/sky/scene";
import type { Locale } from "@/i18n/routing";
import { api, type Birth, type Topic, type TopicReport, type Years } from "@/lib/api";
import { device, useDevice, type Profile } from "@/lib/device";
import { useAction } from "@/lib/use-action";
import { TopicReportView } from "./topic-report";

const OFFERED = ["career", "marriage", "personal", "family", "education", "finance", "timeline", "outlook"] as const satisfies Topic[];
const YEARS: Years[] = [1, 5, 10];

/** Makes a report from the connected chart. The second person's details are used once and stay in this page. */
export function Reports() {
  const t = useTranslations();
  const locale = useLocale() as Locale;
  const { profile } = useDevice();
  const action = useAction();
  const forPartner = useAction();
  const birthLine = useBirthLine();
  const [topic, setTopic] = useState<(typeof OFFERED)[number]>("career");
  const [years, setYears] = useState<Years>(1);
  const [partner, setPartner] = useState<Profile | null>(null);
  const [made, setMade] = useState<{ report: TopicReport; birth: Profile } | null>(null);
  const heading = useRef<HTMLHeadingElement>(null);

  useEffect(() => {
    if (made) heading.current?.focus();
  }, [made]);

  const make = (birth: Profile, other: Birth | null) =>
    void action.run(async () => {
      const report = await api.report(birth.birth, topic, locale, topic === "outlook" ? years : null, topic === "marriage" ? other : null);
      setMade({ report, birth });
    });

  return (
    <>
      <Scene instrument>
        <div className="page scene-title print:pb-4">
          <h1>{t("features.reports.name")}</h1>
          <p className="mt-3 max-w-[40ch] text-xl print:hidden">{t("report.intro")}</p>
        </div>
      </Scene>
      <div className="page flex flex-col gap-10 pt-8">
        <div className="flex max-w-[44rem] flex-col gap-8 print:hidden">
          <fieldset>
            <legend className="mb-2 text-xl font-bold">{t("report.about")}</legend>
            <div className="choice">
              {OFFERED.map((value) => (
                <label key={value}>
                  <input type="radio" name="topic" checked={topic === value} onChange={() => setTopic(value)} />
                  {t(`companion.topics.${value}`)}
                </label>
              ))}
            </div>
          </fieldset>
          {topic === "outlook" && (
            <fieldset>
              <legend className="mb-2 text-xl font-bold">{t("report.years")}</legend>
              <div className="choice">
                {YEARS.map((value) => (
                  <label key={value}>
                    <input type="radio" name="years" checked={years === value} onChange={() => setYears(value)} />
                    {t("report.nextYears", { years: value })}
                  </label>
                ))}
              </div>
            </fieldset>
          )}
          {profile ? (
            <>
              <div>
                <p className="text-lg">{t("companion.chart.connected", { birth: birthLine(profile) })}</p>
                <button type="button" className="link mt-1" onClick={device.disconnect}>
                  {t("companion.chart.disconnect")}
                </button>
              </div>
              {topic === "marriage" &&
                (partner ? (
                  <p className="text-lg">
                    {t("report.partnerIs", { birth: birthLine(partner) })}{" "}
                    <button type="button" className="link text-base" onClick={() => setPartner(null)}>
                      {t("report.partnerRemove")}
                    </button>
                  </p>
                ) : (
                  <details className="notice">
                    <summary className="font-bold text-haldi">{t("report.partnerAdd")}</summary>
                    <p className="mt-3 mb-5">{t("report.partnerNote")}</p>
                    <BirthForm action={forPartner} onPhase={() => {}} submitLabel={t("report.partnerSubmit")} onSubmit={async (entered) => setPartner(entered)} />
                  </details>
                ))}
              <Problem action={action} />
              <button type="button" className="button w-fit" disabled={action.busy} onClick={() => make(profile, partner?.birth ?? null)}>
                {t(action.busy ? "form.working" : "report.make")}
              </button>
            </>
          ) : (
            <section className="notice">
              <h2 className="mb-3 text-2xl">{t("companion.chart.title")}</h2>
              <ConnectChart onDone={(entered) => make(entered, null)} />
            </section>
          )}
        </div>
        {made && (
          <article className="border-t border-line pt-8" aria-labelledby="report-title">
            <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
              <div>
                <h2 id="report-title" ref={heading} tabIndex={-1}>
                  {t(`companion.topics.${made.report.topic}`)}
                  {made.report.topic === "outlook" && `: ${t("report.nextYears", { years: made.report.years ?? 1 })}`}
                </h2>
                <p className="mt-1 text-soft">{birthLine(made.birth)}</p>
              </div>
              <button type="button" className="button button-quiet print:hidden" onClick={() => window.print()}>
                {t("report.print")}
              </button>
            </div>
            <TopicReportView report={made.report} full />
          </article>
        )}
      </div>
    </>
  );
}
