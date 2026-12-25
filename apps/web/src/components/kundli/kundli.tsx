"use client";

import { useTranslations } from "next-intl";
import { useState } from "react";
import { Scene } from "@/components/sky/scene";
import { api, type Birth, type Chart, type Place } from "@/lib/api";
import type { Phase } from "@/lib/sky";
import { useAction } from "@/lib/use-action";
import { BirthForm } from "./birth-form";
import { Result } from "./result";

export type Entered = { birth: Birth; place: Place };

/** Birth details live only in this component: never in the address, browser storage or an account. */
export function Kundli() {
  const t = useTranslations();
  const action = useAction();
  const [result, setResult] = useState<(Entered & { chart: Chart }) | null>(null);
  const [phase, setPhase] = useState<Phase | null>(null);

  async function calculate(entered: Entered) {
    setResult({ ...entered, chart: await api.chart(entered.birth) });
    window.scrollTo({ top: 0, behavior: "instant" });
  }

  return (
    <>
      {/* Kept while the chart is shown, so that the details are still there to change. */}
      <div hidden={result !== null}>
        <Scene phase={phase} instrument>
          <div className="page scene-title">
            <h1>{t("home.start")}</h1>
            <p className="mt-3 max-w-[34ch] text-xl">{t("kundli.intro")}</p>
          </div>
        </Scene>
        <div className="page pt-8">
          <div className="flex max-w-[44rem] flex-col gap-8">
            <BirthForm action={action} onSubmit={calculate} onPhase={setPhase} />
            <p className="text-sm text-soft">
              <a href="https://www.geonames.org" className="link">
                {t("kundli.credit")}
              </a>
            </p>
          </div>
        </div>
      </div>
      {result && (
        <Result
          {...result}
          action={action}
          onChange={() => setResult(null)}
          onSecondTime={() =>
            void action.run(() => calculate({ ...result, birth: { ...result.birth, fold: 1 } }))
          }
        />
      )}
    </>
  );
}
