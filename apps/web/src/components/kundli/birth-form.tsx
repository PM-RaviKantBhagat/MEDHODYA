"use client";

import { useFormatter, useTranslations } from "next-intl";
import { useState } from "react";
import { Field, Form, Select, text } from "@/components/form";
import type { Birth, Place } from "@/lib/api";
import { AppError } from "@/lib/errors";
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
}: {
  action: ReturnType<typeof useAction>;
  onSubmit: (entered: Entered) => Promise<void>;
}) {
  const t = useTranslations("kundli");
  const format = useFormatter();
  const [accuracy, setAccuracy] = useState<Birth["accuracy"]>("exact");
  const [place, setPlace] = useState<Place | null>(null);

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
    <Form action={action} submit={t("submit")} onSubmit={submit}>
      <fieldset>
        <legend className="mb-1 text-lg font-semibold">{t("date")}</legend>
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
        <p className="mt-1 text-sm text-ink-soft">{t("midnightHint")}</p>
      </fieldset>
      <fieldset>
        <legend className="mb-1 text-lg font-semibold">{t("accuracy")}</legend>
        {ACCURACY.map((value) => (
          <label key={value} className="flex min-h-11 items-center gap-3">
            <input
              type="radio"
              name="accuracy"
              className="check mt-0"
              checked={accuracy === value}
              onChange={() => setAccuracy(value)}
            />
            {t(value)}
          </label>
        ))}
      </fieldset>
      {accuracy !== "unknown" && (
        <fieldset>
          <legend className="mb-1 text-lg font-semibold">{t("time")}</legend>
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
      <PlaceField chosen={place} onChoose={setPlace} />
    </Form>
  );
}
