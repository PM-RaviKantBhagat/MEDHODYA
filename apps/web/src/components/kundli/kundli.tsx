"use client";

import { useTranslations } from "next-intl";
import { useState } from "react";
import { api, type Birth, type Chart, type Place } from "@/lib/api";
import { useAction } from "@/lib/use-action";
import { BirthForm } from "./birth-form";
import { Result } from "./result";

export type Entered = { birth: Birth; place: Place };

/** Birth details live only in this component: never in the address, browser storage or an account. */
export function Kundli() {
  const t = useTranslations();
  const action = useAction();
  const [result, setResult] = useState<(Entered & { chart: Chart }) | null>(null);

  async function calculate(entered: Entered) {
    setResult({ ...entered, chart: await api.chart(entered.birth) });
  }

  return (
    <div className="page pt-12">
      {/* Kept while the chart is shown, so that the details are still there to change. */}
      <div className="narrow flex flex-col gap-6" hidden={result !== null}>
        <h1 className="text-4xl">{t("home.start")}</h1>
        <p className="text-lg">{t("kundli.intro")}</p>
        <BirthForm action={action} onSubmit={calculate} />
        <p className="text-sm text-ink-soft">
          <a href="https://www.geonames.org" className="link">
            {t("kundli.credit")}
          </a>
        </p>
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
    </div>
  );
}
