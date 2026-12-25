"use client";

import { useLocale, useTranslations } from "next-intl";
import { useEffect, useRef, useState } from "react";
import { Form, Select, text } from "@/components/form";
import { ResultExplainer } from "@/components/explanation/result-explainer";
import { PlaceField, usePlaceName } from "@/components/kundli/place-field";
import { dateIn, NEW_DELHI } from "@/components/panchang/panchang";
import { Scene } from "@/components/sky/scene";
import { api, OCCASIONS, type Muhurat, type Occasion, type Place } from "@/lib/api";
import { AppError } from "@/lib/errors";
import { useAction } from "@/lib/use-action";

const DAYS = 90;
type Shown = { first: string; place: Place; found: Muhurat };

export function MuhuratSearch() {
  const t = useTranslations();
  const action = useAction();
  const [place, setPlace] = useState<Place | null>(NEW_DELHI);
  const from = useRef<HTMLInputElement>(null);
  const [shown, setShown] = useState<Shown | null>(null);

  // The date today is only known in the browser; the page itself is built ahead of time.
  useEffect(() => {
    if (from.current && !from.current.value) from.current.value = dateIn(NEW_DELHI.timezone);
  }, []);

  return (
    <>
      <Scene instrument>
        <div className="page scene-title">
          <h1>{t("features.muhurat.name")}</h1>
          <p className="mt-3 max-w-[40ch] text-xl">{t("muhurat.intro")}</p>
        </div>
      </Scene>
      <div className="page grid gap-x-16 gap-y-14 pt-8 lg:grid-cols-[20rem_1fr]">
        <div>
          <Form
            action={action}
            submit={t("muhurat.submit")}
            onSubmit={async (data) => {
              if (!place) throw new AppError("city_required");
              const first = text(data, "date");
              setShown({ first, place, found: await api.muhurat(text(data, "occasion") as Occasion, first, DAYS, place) });
            }}
          >
            <Select label={t("muhurat.occasion")} name="occasion">
              {OCCASIONS.map((o) => (
                <option key={o} value={o}>
                  {t(`muhurat.occasions.${o}`)}
                </option>
              ))}
            </Select>
            <div>
              <label htmlFor="muhurat-date" className="mb-1 block font-semibold">
                {t("muhurat.from")}
              </label>
              <input
                id="muhurat-date" name="date" type="date" className="field" min="1800-01-01" max="2100-09-30" required
                ref={from}
              />
            </div>
            <PlaceField chosen={place} onChoose={setPlace} label={t("panchang.place")} />
          </Form>
        </div>
        <div aria-live="polite">{shown && <Found {...shown} />}</div>
      </div>
    </>
  );
}

function Found({ first, place, found }: Shown) {
  const t = useTranslations("muhurat");
  const panchang = useTranslations("panchang");
  const names = useTranslations("kundli");
  const locale = useLocale();
  const placeName = usePlaceName()(place);
  const heading = useRef<HTMLHeadingElement>(null);
  const tithis = panchang.raw("tithis") as string[];
  const nakshatras = names.raw("nakshatras") as string[];

  useEffect(() => heading.current?.focus(), [found]);

  const format = (options: Intl.DateTimeFormatOptions) => new Intl.DateTimeFormat(`${locale}-IN`, options);
  const plain = (date: string | number, options: Intl.DateTimeFormatOptions) =>
    format({ timeZone: "UTC", ...options }).format(typeof date === "number" ? date : new Date(`${date}T00:00Z`));
  const last = Date.parse(`${first}T00:00Z`) + (DAYS - 1) * 86_400_000;
  /** A time carries its date when that differs from the one just before it on the page. */
  const time = (iso: string, day: string) =>
    format({
      timeZone: place.timezone, hour: "numeric", minute: "2-digit", hour12: true,
      ...(dateIn(place.timezone, new Date(iso)) === day ? {} : { day: "numeric", month: "short" }),
    }).format(new Date(iso));
  const tithi = (n: number) => `${panchang(n <= 15 ? "bright" : "dark")} ${tithis[(n - 1) % 15]}`;

  return (
    <div className="flex flex-col gap-12">
      <div>
        <h2 ref={heading} tabIndex={-1} className="text-3xl leading-tight font-extrabold sm:text-4xl">
          {t("found", { count: found.days.length })}
        </h2>
        <p className="mt-2 text-xl">
          {t("title", {
            occasion: t(`occasions.${found.occasion}`),
            place: placeName,
            first: plain(first, { day: "numeric", month: "long" }),
            last: plain(last, { dateStyle: "long" }),
          })}
        </p>
        <p className="mt-2 max-w-[44rem] text-soft">{t(`about.${found.occasion}`)}</p>
      </div>

      {found.days.length > 0 && (
        <ol className="divide-y divide-line border-y border-line">
          {found.days.map((day) => (
            <li key={day.date} data-day={day.date} className="grid gap-x-8 gap-y-2 py-5 sm:grid-cols-[11rem_1fr]">
              <h3 className="text-2xl leading-tight font-bold">
                {plain(day.date, { day: "numeric", month: "long" })}
                <span className="mt-1 block text-base font-normal text-soft">{plain(day.date, { weekday: "long" })}</span>
              </h3>
              <div>
                <ul className="flex flex-col gap-2">
                  {day.times.map((slot) => (
                    <li key={slot.start}>
                      <span className="font-bold text-haldi">{t("range", { start: time(slot.start, day.date), end: time(slot.end, dateIn(place.timezone, new Date(slot.start))) })}</span>
                      <span className="block text-sm text-soft">{t("in", { tithi: tithi(slot.tithi), nakshatra: nakshatras[slot.nakshatra - 1] ?? "" })}</span>
                    </li>
                  ))}
                </ul>
                {day.cautions.map((caution) => (
                  <p key={caution} className="mt-2 text-rose">
                    {t(`cautions.${caution}`)}
                  </p>
                ))}
              </div>
            </li>
          ))}
        </ol>
      )}

      {found.closed.length > 0 && (
        <section className="max-w-[44rem]">
          <h3 className="text-2xl font-bold">{t("closedTitle")}</h3>
          <ul className="mt-2 list-disc pl-5">
            {found.closed.map(({ reason, first: start, last: end }) => (
              <li key={reason + start}>
                {t(`closed.${reason}`, { first: plain(start, { day: "numeric", month: "long" }), last: plain(end, { day: "numeric", month: "long" }) })}
              </li>
            ))}
          </ul>
        </section>
      )}

      <section className="notice max-w-[44rem]">
        <h3 className="text-2xl font-bold">{t("askTitle")}</h3>
        <p className="mt-2">{t("ask")}</p>
      </section>

      <ResultExplainer topic="muhurat" />
      <section className="max-w-[44rem]">
        <h3 className="text-2xl font-bold">{t("method")}</h3>
        <p className="mt-2">{t("source", { rules: found.rules_version, version: found.convention_version })}</p>
        <p className="mt-2">{t("rahu")}</p>
        <p className="mt-2">{t("review")}</p>
      </section>
    </div>
  );
}
