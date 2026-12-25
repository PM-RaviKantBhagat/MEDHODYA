"use client";

import { useLocale, useTranslations } from "next-intl";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { Form, text } from "@/components/form";
import { ResultExplainer } from "@/components/explanation/result-explainer";
import { PlaceField, usePlaceName } from "@/components/kundli/place-field";
import { Graha } from "@/components/sky/graha";
import { Scene } from "@/components/sky/scene";
import { api, type Panchang, type Place, type Span, type Window } from "@/lib/api";
import { AppError } from "@/lib/errors";
import { useAction } from "@/lib/use-action";

export const NEW_DELHI: Place = {
  id: 1261481, name: "New Delhi", name_hi: "नई दिल्ली", region: "Delhi", region_hi: "दिल्ली", country: "IN",
  latitude: 28.6214, longitude: 77.2148, timezone: "Asia/Kolkata",
};
/** The date on the clock there, as 2026-12-25. */
export const dateIn = (timezone: string, moment = new Date()) => new Intl.DateTimeFormat("en-CA", { timeZone: timezone }).format(moment);

type Shown = { date: string; place: Place; day: Panchang };

export function PanchangDay() {
  const t = useTranslations();
  const action = useAction();
  const [place, setPlace] = useState<Place | null>(NEW_DELHI);
  const [shown, setShown] = useState<Shown | null>(null);
  const [date, setDate] = useState("");
  const started = useRef(false);

  const { run } = action;

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    const today = dateIn(NEW_DELHI.timezone);
    setDate(today);
    void run(async () => setShown({ date: today, place: NEW_DELHI, day: await api.panchang(today, NEW_DELHI) }));
  }, [run]);

  return (
    <>
      <Scene instrument>
        <div className="page scene-title">
          <h1>{t("features.panchang.name")}</h1>
          <p className="mt-3 max-w-[34ch] text-xl">{t("panchang.intro")}</p>
        </div>
      </Scene>
      <div className="page grid gap-x-16 gap-y-14 pt-8 lg:grid-cols-[20rem_1fr]">
        <div>
          <Form
            action={action}
            submit={t("panchang.submit")}
            onSubmit={async (data) => {
              if (!place) throw new AppError("city_required");
              const chosen = text(data, "date");
              setShown({ date: chosen, place, day: await api.panchang(chosen, place) });
            }}
          >
            <div>
              <label htmlFor="panchang-date" className="mb-2 block text-xl font-bold">
                {t("panchang.date")}
              </label>
              <input
                id="panchang-date" name="date" type="date" className="field" min="1800-01-01" max="2100-12-31" required
                value={date} onChange={(e) => setDate(e.target.value)}
              />
            </div>
            <PlaceField chosen={place} onChoose={setPlace} label={t("panchang.place")} />
          </Form>
        </div>
        <div aria-live="polite">{shown && <Day {...shown} />}</div>
      </div>
    </>
  );
}

function Day({ date, place, day }: Shown) {
  const t = useTranslations("panchang");
  const names = useTranslations("kundli");
  const locale = useLocale();
  const placeName = usePlaceName()(place);
  const list = (key: Parameters<typeof t.raw>[0]) => t.raw(key) as string[];
  const signs = names.raw("signs") as string[];
  const format = (options: Intl.DateTimeFormatOptions) => new Intl.DateTimeFormat(`${locale}-IN`, options);

  const clock = format({ timeZone: place.timezone, hour: "numeric", minute: "2-digit", hour12: true });
  const withDay = format({ timeZone: place.timezone, day: "numeric", month: "short", hour: "numeric", minute: "2-digit", hour12: true });
  /** A time on another date carries that date. */
  const time = (iso: string) => (dateIn(place.timezone, new Date(iso)) === date ? clock : withDay).format(new Date(iso));
  const range = ({ start, end }: Window) => t("range", { start: time(start), end: time(end) });

  /** The one at sunrise first, then any that follow before the next sunrise. */
  const spans = (all: Span[], name: (n: number) => string): ReactNode =>
    all.map((span, i) => (
      <span key={span.start} className={`block ${i === 0 ? "font-semibold" : ""}`}>
        {name(span.number)} <span className="font-normal text-soft">{t(i === 0 ? "until" : "after", { time: time(span.end) })}</span>
      </span>
    ));
  const pick = (from: string[]) => (n: number) => from[n - 1] ?? "";
  const tithi = (n: number) => `${t(n <= 15 ? "bright" : "dark")} ${list("tithis")[n === 30 ? 15 : (n - 1) % 15]}`;
  const month = (n: number) => {
    const name = pick(list("months"))(n);
    return day.month.adhika ? t("adhika", { month: name }) : name;
  };
  const { amanta, purnimanta } = day.month;

  const rows = (items: [string, ReactNode][]) => (
    <dl className="mt-3 divide-y divide-line">
      {items.map(([name, value]) => (
        <div key={name} className="grid gap-x-6 py-2.5 sm:grid-cols-[9rem_1fr]">
          <dt className="text-soft">{name}</dt>
          <dd>{value}</dd>
        </div>
      ))}
    </dl>
  );

  return (
    <div className="flex flex-col gap-10">
      <div className="flex items-center gap-5">
        {/* The Moon as it looks on this tithi: each one is 12 degrees further from the Sun. */}
        <span className="tithi-moon">
          <Graha planet="moon" moonAhead={((day.tithi[0]?.number ?? 15) - 0.5) * 12} />
        </span>
        <div>
          <p className="text-3xl leading-tight font-extrabold [font-stretch:112%] sm:text-4xl">{day.tithi[0] && tithi(day.tithi[0].number)}</p>
          <h2 className="mt-2 text-xl font-medium [font-stretch:100%]">
            {t("title", { date: format({ timeZone: "UTC", dateStyle: "long" }).format(new Date(`${date}T00:00Z`)), place: placeName })}
          </h2>
        </div>
      </div>
      <div className="grid gap-x-12 gap-y-10 xl:grid-cols-2">
        <section>
          <h3 className="text-2xl font-bold [font-stretch:112%]">{t("limbs")}</h3>
          {rows([
            [t("tithi"), spans(day.tithi, tithi)],
            [t("weekday"), <span key="day" className="font-semibold">{pick(list("weekdays"))(day.weekday)}</span>],
            [t("nakshatra"), spans(day.nakshatra, pick(names.raw("nakshatras") as string[]))],
            [t("yoga"), spans(day.yoga, pick(list("yogas")))],
            [t("karana"), spans(day.karana, pick(list("karanas")))],
            [t("month"), amanta === purnimanta ? month(amanta) : t("schemes", { amanta: month(amanta), purnimanta: month(purnimanta) })],
            [t("yearsLabel"), t("years", { vikram: String(day.month.vikram_year), shaka: String(day.month.shaka_year) })],
          ])}
          {day.month.kshaya && <p className="mt-2">{t("kshaya")}</p>}
          <p className="mt-2 text-sm text-soft">{t("yearNote")}</p>
        </section>
        <div className="flex flex-col gap-10">
          <section>
            <h3 className="text-2xl font-bold [font-stretch:112%]">{t("sunMoon")}</h3>
            {rows([
              [t("sunrise"), time(day.sunrise)],
              [t("sunset"), time(day.sunset)],
              [t("moonrise"), day.moonrise ? time(day.moonrise) : t("none")],
              [t("moonset"), day.moonset ? time(day.moonset) : t("none")],
              [t("sunSign"), spans(day.sun_sign, pick(signs))],
              [t("moonSign"), spans(day.moon_sign, pick(signs))],
            ])}
          </section>
          <section>
            <h3 className="text-2xl font-bold [font-stretch:112%]">{t("parts")}</h3>
            {rows([
              [t("rahu"), range(day.rahu_kaal)],
              [t("yamaganda"), range(day.yamaganda)],
              [t("gulika"), range(day.gulika)],
            ])}
            <p className="mt-2 text-sm text-soft">{t("partsNote")}</p>
          </section>
        </div>
      </div>
      <ResultExplainer topic="panchang" />
      <section className="max-w-[44rem]">
        <h3 className="text-2xl font-bold [font-stretch:112%]">{t("method")}</h3>
        <p className="mt-2">{t("methodBody", { version: day.convention_version })}</p>
        <p className="mt-2">{t("review")}</p>
      </section>
    </div>
  );
}
