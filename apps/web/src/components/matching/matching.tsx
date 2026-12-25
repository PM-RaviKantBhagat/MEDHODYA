"use client";

import { useTranslations, type Messages } from "next-intl";
import { useEffect, useRef, useState } from "react";
import { BirthForm } from "@/components/kundli/birth-form";
import { ResultExplainer } from "@/components/explanation/result-explainer";
import type { Entered } from "@/components/kundli/kundli";
import { Readings } from "@/components/readings/readings";
import { Scene } from "@/components/sky/scene";
import { api, type Birth, type Koota, type Match, type Planet } from "@/lib/api";
import type { Phase } from "@/lib/sky";
import { useAction } from "@/lib/use-action";

type Person = "bride" | "groom";
type Value = keyof Messages["matching"]["values"];

/** Birth details live only in this component: never in the address, browser storage or an account. */
export function Matching() {
  const t = useTranslations();
  const action = useAction();
  const [bride, setBride] = useState<Entered | null>(null);
  const [step, setStep] = useState<Person>("bride");
  const [result, setResult] = useState<{ match: Match; births: Record<Person, Birth> } | null>(null);
  const [phase, setPhase] = useState<Record<Person, Phase | null>>({ bride: null, groom: null });
  const heading = useRef<HTMLHeadingElement>(null);
  const moved = useRef(false);

  // The next step replaces this one, so a screen reader is taken to its heading.
  useEffect(() => {
    if (moved.current && !result) heading.current?.focus();
  }, [step, result]);

  function show(person: Person) {
    moved.current = true;
    setResult(null);
    setStep(person);
  }

  async function submit(entered: Entered) {
    if (step === "bride") {
      setBride(entered);
      return show("groom");
    }
    if (!bride) return;
    const births = { bride: bride.birth, groom: entered.birth };
    setResult({ match: await api.match(births.bride, births.groom), births });
    window.scrollTo({ top: 0, behavior: "instant" });
  }

  return (
    <>
      <div hidden={result !== null}>
        <Scene phase={phase[step]} instrument>
          <div className="page scene-title">
            <h1>{t("features.marriage.name")}</h1>
            <p className="mt-3 max-w-[34ch] text-xl">{t("matching.intro")}</p>
          </div>
        </Scene>
        <div className="page pt-8">
          <div className="flex max-w-[44rem] flex-col gap-8">
            <div>
              <p className="text-soft">{t("matching.step", { step: step === "bride" ? 1 : 2 })}</p>
              <h2 ref={heading} tabIndex={-1}>
                {t(`matching.${step}`)}
              </h2>
            </div>
            {/* Both forms stay in place, so that what was typed is still there to change. */}
            {(["bride", "groom"] as const).map((person) => (
              <div key={person} hidden={step !== person}>
                <BirthForm
                  action={action}
                  onSubmit={submit}
                  onPhase={(next) => setPhase((all) => ({ ...all, [person]: next }))}
                  submitLabel={t(person === "bride" ? "matching.next" : "matching.submit")}
                />
              </div>
            ))}
            {step === "groom" && (
              <button type="button" className="link w-fit" onClick={() => show("bride")}>
                {t("matching.changeBride")}
              </button>
            )}
          </div>
        </div>
      </div>
      {result && <Points {...result} onChange={show} />}
    </>
  );
}

function Points({ match, births, onChange }: { match: Match; births: Record<Person, Birth>; onChange: (person: Person) => void }) {
  const t = useTranslations("matching");
  const names = useTranslations("kundli");
  const tReadings = useTranslations("readings");
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => heading.current?.focus(), []);
  const signs = names.raw("signs") as string[];
  const nakshatras = names.raw("nakshatras") as string[];

  function value({ name }: Koota, of: string | number): string {
    if (typeof of === "number") return t("place", { count: of });
    return name === "graha_maitri" ? names(`planets.${of as Planet}`) : t(`values.${of as Value}`);
  }

  return (
    <>
      <Scene instrument>
        <div className="page scene-title">
          <h1 ref={heading} tabIndex={-1}>
            {t("title")}
          </h1>
          <p className="mt-3 text-3xl font-extrabold text-haldi sm:text-5xl">
            {match.lowest === match.highest
              ? t("total", { points: match.lowest })
              : t("range", { low: match.lowest, high: match.highest })}
          </p>
        </div>
      </Scene>
      <div className="page flex flex-col gap-12 pt-8">
        <dl className="grid gap-x-12 gap-y-6 sm:grid-cols-2">
          {(["bride", "groom"] as const).map((person) => {
            const moon = match[person];
            return (
              <div key={person}>
                <dt className="text-soft">{t(person)}</dt>
                <dd className="text-xl font-bold">
                  {moon
                    ? t("moonOf", { sign: signs[moon.sign - 1] ?? "", nakshatra: nakshatras[moon.nakshatra - 1] ?? "", pada: moon.pada })
                    : t("moonOpen")}
                </dd>
                <dd>
                  <button type="button" className="link min-h-11" onClick={() => onChange(person)}>
                    {t(person === "bride" ? "changeBride" : "changeGroom")}
                  </button>
                </dd>
              </div>
            );
          })}
        </dl>

        {match.kootas.length === 0 ? (
          <p className="max-w-[44rem]">{t("open")}</p>
        ) : (
          <ol className="grid gap-x-12 md:grid-cols-2">
            {match.kootas.map((koota) => (
              <li key={koota.name} data-koota={koota.name} className="border-b border-line py-5">
                <div className="flex items-baseline justify-between gap-4">
                  <h2 className="text-2xl">{t(`names.${koota.name}`)}</h2>
                  <p className="text-xl font-bold text-haldi">{t("of", { points: koota.points, most: koota.most })}</p>
                </div>
                <dl className="mt-1 flex flex-wrap gap-x-6">
                  {(["bride", "groom"] as const).map((person) => (
                    <div key={person} className="flex gap-2">
                      <dt className="text-soft">{t(person)}</dt>
                      <dd className="font-semibold">{value(koota, koota[person])}</dd>
                    </div>
                  ))}
                </dl>
                <p className="mt-1 text-sm text-soft">{t(`about.${koota.name}`)}</p>
                {koota.printed_elsewhere !== null && (
                  <p className="mt-1 text-sm text-soft">{t("elsewhere", { points: koota.printed_elsewhere })}</p>
                )}
              </li>
            ))}
          </ol>
        )}

        {match.exceptions.length > 0 && (
          <section className="max-w-[44rem]">
            <h2>{t("exceptionsTitle")}</h2>
            <ul className="mt-2 list-disc pl-5">
              {match.exceptions.map((code) => (
                <li key={code}>{t(`exceptions.${code}`)}</li>
              ))}
            </ul>
            <p className="mt-2">{t("exceptionsNote")}</p>
          </section>
        )}

        {(["bride", "groom"] as const).map((person) => (
          <Readings
            key={person}
            birth={births[person]}
            title={tReadings(`marriage.${person}`)}
            intro={tReadings("marriage.intro")}
            areas={["marriage", "nature", "family", "friends", "comfort"]}
            planets={["moon", "venus"]}
            periods="none"
          />
        ))}

        <ResultExplainer topic="marriage" />

        <section className="max-w-[44rem]">
          <h2>{t("method")}</h2>
          <p className="mt-2">{t("source", { rules: match.rules_version, version: match.convention_version })}</p>
          <p className="mt-2">{t("care")}</p>
        </section>
      </div>
    </>
  );
}
