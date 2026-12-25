"use client";

import { useLocale, useTranslations } from "next-intl";
import { useEffect, useState, type ReactNode } from "react";
import { api, type Chart } from "@/lib/api";
import { clockIn, UJJAIN } from "@/lib/sky";
import { Reading } from "./reading";
import { Scene } from "./scene";
import { Wheel, type Picked } from "./wheel";

const FRESH_MS = 5 * 60_000;
let latest: { at: number; chart: Promise<Chart> } | null = null;

/** One request for everyone who comes back to this page within five minutes. */
function chartNow(): { at: number; chart: Promise<Chart> } {
  if (latest && Date.now() - latest.at < FRESH_MS) return latest;
  const { date, time } = clockIn(UJJAIN.timezone);
  const chart = api.chart({
    ...UJJAIN, birth_date: date, local_time: `${time}:00`, accuracy: "exact", uncertainty_minutes: null, fold: null,
  });
  chart.catch(() => (latest = null));
  return (latest = { at: Date.now(), chart });
}

/** The home page's opening: the real sky at this moment, from the same engine that makes a Kundli. */
export function SkyNow({ children }: { children: ReactNode }) {
  const t = useTranslations("sky");
  const locale = useLocale();
  const [chart, setChart] = useState<Chart | null>(null);
  const [failed, setFailed] = useState(false);
  const [picked, setPicked] = useState<Picked>("moon");

  useEffect(() => {
    let here = true;
    chartNow().chart.then(
      (found) => here && setChart(found),
      () => here && setFailed(true),
    );
    return () => void (here = false);
  }, []);

  const time =
    chart &&
    new Intl.DateTimeFormat(`${locale}-IN`, { timeStyle: "short", hour12: true, timeZone: UJJAIN.timezone }).format(new Date(chart.utc));
  return (
    <div className="stage">
      <Scene>
        <div className="page grid gap-x-10 lg:grid-cols-[1fr_auto]">
          <div className="flex flex-col items-start gap-5 pt-8 pb-10 lg:pt-20 lg:pb-32">{children}</div>
          <div className="lg:self-end lg:pt-6">
            <Wheel chart={chart} picked={picked} onPick={setPicked} label={t("now")} />
          </div>
        </div>
      </Scene>
      <section className="page under-wheel lg:min-h-[21rem] lg:pt-10">
        <div className="flex flex-col gap-5 lg:max-w-[31rem]">
          <div>
            <h2>{t("now")}</h2>
            {time && <p className="mt-1 text-soft">{t("nowAt", { time })}</p>}
          </div>
          {/* Holds its height, so that nothing below jumps when the planets arrive. */}
          <div className={failed ? "" : "min-h-[20rem]"}>
            {chart && <Reading chart={chart} picked={picked} onPick={setPicked} />}
          </div>
          <p role="status">{failed && t("failed")}</p>
          <p className="text-sm text-soft">{t("diagram")}</p>
        </div>
      </section>
    </div>
  );
}
