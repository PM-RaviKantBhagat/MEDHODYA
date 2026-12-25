"use client";

import { useFormatter, useTranslations } from "next-intl";
import { useState, type FormEvent } from "react";
import { Field, Form, Select, text } from "@/components/form";
import { SkyWindow } from "@/components/sky/scene";
import type { Birth, Place } from "@/lib/api";
import { AppError } from "@/lib/errors";
import { momentOf, phaseAt, sunAt, UJJAIN, type Phase } from "@/lib/sky";
import type { useAction } from "@/lib/use-action";
import type { Entered } from "./kundli";
import { PlaceField } from "./place-field";

const ACCURACY = ["exact", "approximate", "unknown"] as const;
const UNCERTAINTY = [5, 10, 15, 30, 60, 120];
const two = (n: number) => String(n).padStart(2, "0");

function readDate(data: FormData): string {
  const [year, month, day] = [Number(text(data, "year")), Number(text(data, "month")), Number(text(data, "day"))];
  const date = new Date(Date.UTC(year, month - 1, day));
  if (date.getUTCMonth() !== month - 1 || date.getUTCDate() !== day) throw new AppError("date_impossible");
  return `${year}-${two(month)}-${two(day)}`;
}

function readTime(data: FormData): string {
  const hour = (Number(text(data, "hour")) % 12) + (text(data, "period") === "pm" ? 12 : 0);
  return `${two(hour)}:${two(Number(text(data, "minute")))}:00`;
}

export function BirthForm({
  action,
  onSubmit,
  onPhase,
  submitLabel,
}: {
  action: ReturnType<typeof useAction>;
  onSubmit: (entered: Entered) => Promise<void>;
  /** The hour being entered, so that the page can show its sky. */
  onPhase: (phase: Phase | null) => void;
  /** Left out for a Kundli. */
  submitLabel?: string;
}) {
  const t = useTranslations("kundli");
  const tSky = useTranslations("sky");
  const format = useFormatter();
  const [accuracy, setAccuracy] = useState<Birth["accuracy"]>("exact");
  const [place, setPlace] = useState<Place | null>(null);

  const [clock, setClock] = useState<number | null>(null);

  const skyFor = (at: number | null, spot: Place | null) => {
    if (at === null) return null;
    const where = spot ?? UJJAIN;
    const moment = momentOf(at, where.timezone);
    return { phase: phaseAt(moment, where), sun: sunAt(moment, where) };
  };
  const sky = accuracy === "unknown" ? null : skyFor(clock, place);

  function readClock(event: FormEvent<HTMLElement>) {
    const form = event.currentTarget.closest("form");
    if (!form) return;
    const data = new FormData(form);
    const [hour, minute, year] = [text(data, "hour"), text(data, "minute"), Number(text(data, "year"))];
    const complete = Number(hour) >= 1 && Number(hour) <= 12 && Number(minute) <= 59 && text(data, "period");
    const next = complete
      ? Date.UTC(year >= 1800 && year <= 2100 ? year : 2000, Number(text(data, "month") || 3) - 1, Number(text(data, "day")) || 21, ...(readTime(data).split(":").map(Number) as [number, number]))
      : null;
    setClock(next);
    onPhase(skyFor(next, place)?.phase ?? null);
  }

  async function submit(data: FormData) {
    const birth_date = readDate(data);
    if (!place) throw new AppError("place_required");
    const { latitude, longitude, timezone } = place;
    await onSubmit({
      place,
      birth: {
        birth_date,
        local_time: accuracy === "unknown" ? null : readTime(data),
        accuracy,
        uncertainty_minutes: accuracy === "approximate" ? Number(text(data, "uncertainty")) : null,
        fold: null,
        latitude,
        longitude,
        timezone,
      },
    });
  }

  return (
    <Form action={action} submit={submitLabel ?? t("submit")} onSubmit={submit}>
      <div className="flex flex-col gap-9" onChange={readClock}>
        <fieldset>
          <legend className="mb-2 text-xl font-bold">{t("date")}</legend>
          <div className="grid grid-cols-[1fr_1.6fr_1.2fr] gap-3">
            <Field label={t("day")} name="day" type="number" inputMode="numeric" min={1} max={31} required />
            <Select label={t("month")} name="month" defaultValue="" required>
              <option value="" disabled>
                {t("choose")}
              </option>
              {Array.from({ length: 12 }, (_, i) => (
                <option key={i} value={i + 1}>
                  {format.dateTime(new Date(Date.UTC(2000, i, 1)), { month: "long", timeZone: "UTC" })}
                </option>
              ))}
            </Select>
            <Field label={t("year")} name="year" type="number" inputMode="numeric" min={1800} max={2100} required />
          </div>
          <p className="mt-1 text-sm text-soft">{t("midnightHint")}</p>
        </fieldset>
        <fieldset>
          <legend className="mb-2 text-xl font-bold">{t("accuracy")}</legend>
          <div className="choice max-sm:flex max-sm:flex-col">
            {ACCURACY.map((value) => (
              <label key={value}>
                <input
                  type="radio"
                  name="accuracy"
                  checked={accuracy === value}
                  onChange={() => setAccuracy(value)}
                />
                {t(value)}
              </label>
            ))}
          </div>
        </fieldset>
        {accuracy !== "unknown" && (
          <fieldset>
            <legend className="mb-2 text-xl font-bold">{t("time")}</legend>
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-[1fr_1fr_2.4fr]">
              <Field label={t("hour")} name="hour" type="number" inputMode="numeric" min={1} max={12} required />
              <Field label={t("minute")} name="minute" type="number" inputMode="numeric" min={0} max={59} required />
              <div className="col-span-2 sm:col-span-1">
                <Select label={t("period")} name="period" defaultValue="" required>
                  <option value="" disabled>
                    {t("choose")}
                  </option>
                  <option value="am">{t("am")}</option>
                  <option value="pm">{t("pm")}</option>
                </Select>
              </div>
            </div>
            {sky && (
              <div className="mt-4">
                <SkyWindow {...sky} label={tSky(`phases.${sky.phase}`)} />
                <p className="mt-2 text-sm text-soft">{tSky("windowHint")}</p>
              </div>
            )}
          </fieldset>
        )}
        {accuracy === "approximate" && (
          <Select label={t("uncertainty")} name="uncertainty" defaultValue={15}>
            {UNCERTAINTY.map((count) => (
              <option key={count} value={count}>
                {t("minutes", { count })}
              </option>
            ))}
          </Select>
        )}
        <PlaceField
          chosen={place}
          onChoose={(next) => {
            setPlace(next);
            onPhase(accuracy === "unknown" ? null : (skyFor(clock, next)?.phase ?? null));
          }}
        />
      </div>
    </Form>
  );
}
