"use client";

import { useLocale, useTranslations } from "next-intl";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { Problem } from "@/components/form";
import { degrees, Reading } from "@/components/sky/reading";
import { Scene } from "@/components/sky/scene";
import { Wheel, type Picked } from "@/components/sky/wheel";
import { PLANETS, type Chart, type Birth, type Division, type Position, type ReadingReport } from "@/lib/api";
import { phaseAt } from "@/lib/sky";
import type { useAction } from "@/lib/use-action";
import { AshtakavargaTable } from "./ashtakavarga";
import { DashaPeriods } from "./dasha";
import { ResultExplainer } from "@/components/explanation/result-explainer";
import { Drawing, type Style } from "./drawing";
import type { Entered } from "./kundli";
import { usePlaceName } from "./place-field";
import { ShadbalaTable } from "./shadbala";
import { Readings } from "@/components/readings/readings";
import { SummaryLink } from "@/components/readings/summary";
import { KundliSummary } from "./kundli-summary";
import { YogaList } from "./yogas";

const DIVISIONS = ["sign", "d9", "d10"] as const;
const STYLES = ["north", "south"] as const;
const WARNINGS = ["birth_time_unknown", "birth_time_approximate", "historical_offset_check", "time_happened_twice"] as const;

const two = (n: number) => String(n).padStart(2, "0");
function clock(seconds: number): string {
  const all = Math.abs(seconds);
  const parts = [Math.floor(all / 3600), Math.floor(all / 60) % 60, ...(all % 60 ? [all % 60] : [])];
  return `${seconds < 0 ? "−" : ""}${parts.map(two).join(":")}`;
}

function Choice<T extends string>({ legend, options, value, onChange }: {
  legend: string;
  options: { value: T; name: string }[];
  value: T;
  onChange: (value: T) => void;
}) {
  return (
    <fieldset>
      <legend className="mb-1.5 text-soft">{legend}</legend>
      <div className="choice">
        {options.map((option) => (
          <label key={option.value}>
            <input
              type="radio"
              name={legend}
              checked={option.value === value}
              onChange={() => onChange(option.value)}
            />
            {option.name}
          </label>
        ))}
      </div>
    </fieldset>
  );
}

export function Result({ birth, place, chart, action, onChange, onSecondTime }: Entered & {
  chart: Chart;
  action: ReturnType<typeof useAction>;
  onChange: () => void;
  onSecondTime: () => void;
}) {
  const t = useTranslations("kundli");
  const tSky = useTranslations("sky");
  const tReadings = useTranslations("readings");
  const locale = useLocale();
  const placeName = usePlaceName()(place);
  const [division, setDivision] = useState<Division>("sign");
  const [chosenStyle, setStyle] = useState<Style>("north");
  const [picked, setPicked] = useState<Picked>("sun");
  // Kept with its birth, so that a summary never outlives the chart it belongs to.
  const [read, setRead] = useState<{ birth: Birth; report: ReadingReport } | null>(null);
  const report = read?.birth === birth && !read.report.withheld ? read.report : null;
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => heading.current?.focus({ preventScroll: true }), []);

  const signs = t.raw("signs") as string[];
  const nakshatras = t.raw("nakshatras") as string[];
  const either = new Intl.ListFormat(locale, { type: "disjunction" });
  const number = (n: number) => String(n);
  const sign = (n: number) => signs[n - 1] ?? "";
  const nakshatra = (n: number) => nakshatras[n - 1] ?? "";

  /** Dates as written in India, day first. */
  const date = (iso: string, options: Intl.DateTimeFormatOptions) =>
    new Intl.DateTimeFormat(`${locale}-IN`, { timeZone: "UTC", ...options }).format(new Date(iso));

  /** One value; with a rough time the other possible ones after it; with no time every possible one. */
  function value(p: Position, field: keyof Position["varies"], name: (n: number) => string): ReactNode {
    const possible = p.varies[field] ?? [];
    const settled = p[field];
    if (settled === null)
      return possible.length > 0 && possible.length <= 3 ? either.format(possible.map(name)) : t("manyPossible");
    const others = possible.filter((n) => n !== settled);
    if (others.length === 0) return name(settled);
    return (
      <>
        {name(settled)}{" "}
        <span className="block text-sm text-rose">{t("maybe", { others: either.format(others.map(name)) })}</span>
      </>
    );
  }

  const day = date(birth.birth_date, { dateStyle: "long" });
  const time =
    birth.local_time &&
    date(`2000-01-01T${birth.local_time}Z`, { timeStyle: "short", hour12: true });
  const born = birth.accuracy === "exact" ? "bornAt" : birth.accuracy === "approximate" ? "bornRoughly" : "bornUnknown";
  const style = chart.has_birth_time ? chosenStyle : "south";
  const note = !chart.has_birth_time ? "drawingNoteUnknown" : style === "north" ? "drawingNote" : "drawingNoteSouth";
  const moment = date(chart.utc, { dateStyle: "long", timeStyle: "medium", hourCycle: "h23" });
  const warnings = WARNINGS.filter((w) => chart.warnings.includes(w));
  const { moon } = chart.planets;
  const facts: [string, ReactNode][] = [
    [t("lagna"), chart.ascendant ? value(chart.ascendant, "sign", sign) : t("notSettled")],
    [t("moonSign"), value(moon, "sign", sign)],
    [
      t("birthStar"),
      moon.nakshatra && moon.pada && !moon.varies.nakshatra && !moon.varies.pada
        ? t("nakshatraPada", { nakshatra: nakshatra(moon.nakshatra), pada: moon.pada })
        : value(moon, "nakshatra", nakshatra),
    ],
  ];
  const settings: [string, string][] = [
    [t("settings.ayanamsa"), t("settings.ayanamsaValue", { degrees: degrees(chart.ayanamsa_degrees) })],
    [t("settings.houses"), t("settings.housesValue")],
    [t("settings.nodes"), t("settings.nodesValue")],
    [t("settings.moment"), chart.has_birth_time ? moment : t("settings.momentUnknown", { moment })],
    [t("settings.offset"), clock(chart.utc_offset_seconds)],
    [
      t("settings.versions"),
      t("settings.versionsValue", {
        engine: chart.engine_version,
        convention: chart.convention_version,
        ephemeris: chart.ephemeris_version,
        tz: chart.timezone_database_version,
      }),
    ],
  ];
  const rows: { key: string; name: string; position: Position }[] = [
    ...(chart.ascendant ? [{ key: "lagna", name: t("lagna"), position: chart.ascendant }] : []),
    ...PLANETS.map((p) => ({ key: p, name: t(`planets.${p}`), position: chart.planets[p] })),
  ];

  // With no birth time the hour is not known, so the sky keeps the colours of the present.
  const phase = chart.has_birth_time ? phaseAt(new Date(chart.utc), birth) : null;
  const pickedPosition = picked === "lagna" ? chart.ascendant : chart.planets[picked];

  return (
    <>
      <div className={chart.ascendant ? "stage" : undefined}>
        <Scene phase={phase} instrument={!chart.ascendant}>
          <div className="page grid gap-x-10 lg:grid-cols-[1fr_auto]">
            <div className={`flex flex-col items-start gap-5 pt-6 lg:pt-12 ${chart.ascendant ? "pb-10 lg:pb-40" : "pb-36"}`}>
              <h1 ref={heading} tabIndex={-1} className="text-2xl outline-none">
                {t("resultTitle")}
              </h1>
              <p className="max-w-[30ch] text-xl">{t(born, { date: day, time: time ?? "", place: placeName })}</p>
              <dl className="flex flex-col gap-3">
                {facts.map(([name, fact]) => (
                  <div key={name}>
                    <dt>{name}</dt>
                    <dd className="text-3xl leading-tight font-extrabold [font-stretch:112%] sm:text-4xl [&_span]:mt-1 [&_span]:text-white">
                      {fact}
                    </dd>
                  </div>
                ))}
              </dl>
              <button type="button" className="button button-quiet bg-ground/70" onClick={onChange}>
                {t("change")}
              </button>
            </div>
            {chart.ascendant && (
              <div className="lg:self-end lg:pt-6">
                <Wheel chart={chart} picked={picked} onPick={setPicked} label={tSky("birth")} />
              </div>
            )}
          </div>
        </Scene>
        <section className={`page ${chart.ascendant ? "under-wheel lg:min-h-[21rem] lg:pt-10" : "pt-10"}`}>
          <div className="flex flex-col gap-5 lg:max-w-[31rem]">
            {chart.ascendant && <h2>{tSky("birth")}</h2>}
            <Reading chart={chart} picked={picked} onPick={setPicked} />
            {chart.ascendant && <p className="text-sm text-soft">{tSky("diagram")}</p>}
          </div>
        </section>
      </div>

      <div className="page flex flex-col gap-16 pt-14">
        {warnings.length > 0 && (
          <section className="note px-5 py-5">
            <h2 className="text-xl">{t("warningsTitle")}</h2>
            {warnings.map((warning) => (
              <p key={warning} className="mt-2">
                {t(`warnings.${warning}`)}
              </p>
            ))}
            {warnings.includes("time_happened_twice") && (
              <button type="button" className="button button-quiet mt-3" disabled={action.busy} onClick={onSecondTime}>
                {t("useSecond")}
              </button>
            )}
            <Problem action={action} />
          </section>
        )}

        <section className="grid items-center gap-x-14 gap-y-6 lg:grid-cols-[minmax(0,34rem)_1fr]">
          <div className="kundli-paper paper max-w-[34rem] lg:row-span-2">
            <Drawing chart={chart} division={division} style={style} picked={pickedPosition?.[division]} />
          </div>
          <div className="flex flex-col gap-5 max-lg:order-first lg:self-end">
            <Choice
              legend={t("chartKind")}
              options={DIVISIONS.map((d) => ({ value: d, name: t(`divisions.${d}`) }))}
              value={division}
              onChange={setDivision}
            />
            {chart.has_birth_time && (
              <Choice
                legend={t("style")}
                options={STYLES.map((s) => ({ value: s, name: t(s) }))}
                value={style}
                onChange={setStyle}
              />
            )}
          </div>
          <p className="max-w-[44ch] text-soft lg:self-start">{t(note)}</p>
        </section>

        <section>
          <h2 id="positions">{t("tableTitle")}</h2>
          {/* On a phone the table scrolls inside its own box. The box can take focus, so the keyboard can scroll it. */}
          <div className="relative mt-3 overflow-x-auto" role="region" aria-labelledby="positions" tabIndex={0}>
            <table className="positions">
              <thead>
                <tr>
                  {(["planet", "sign", "degree", "house", "nakshatra", "pada"] as const).map((column) => (
                    <th key={column} scope="col">
                      {t(column)}
                    </th>
                  ))}
                  <th scope="col">{t("divisions.d9")}</th>
                  <th scope="col">{t("divisions.d10")}</th>
                </tr>
              </thead>
              <tbody>
                {rows.map(({ key, name, position: p }) => (
                  <tr key={key} data-on={key === picked || undefined}>
                    <th scope="row">
                      {name}
                      {p.retrograde && <span className="block text-sm font-normal">{t("retrograde")}</span>}
                    </th>
                    <td>
                      {value(p, "sign", sign)}
                      {p.near_boundary && p.degree !== null && <span className="block text-sm text-rose">{t("nearBoundary")}</span>}
                    </td>
                    <td>{p.degree === null ? t("manyPossible") : degrees(p.degree)}</td>
                    <td>{key === "lagna" ? 1 : value(p, "house", number)}</td>
                    <td>{value(p, "nakshatra", nakshatra)}</td>
                    <td>{value(p, "pada", number)}</td>
                    <td>{value(p, "d9", sign)}</td>
                    <td>{value(p, "d10", sign)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        {report && <SummaryLink />}

        {/* The second of two equal clock times is another birth, so it is read again. */}
        <Readings
          key={birth.fold}
          birth={birth}
          title={tReadings("kundli.title")}
          intro={tReadings("kundli.intro")}
          onReport={(report) => setRead({ birth, report })}
        />

        <DashaPeriods chart={chart} timezone={birth.timezone} />

        <YogaList chart={chart} />

        <AshtakavargaTable chart={chart} />

        <ShadbalaTable chart={chart} />

        {report && <KundliSummary chart={chart} report={report} timezone={birth.timezone} />}

        <ResultExplainer topic="kundli" />

        <section>
          <h2>{t("settingsTitle")}</h2>
          <p className="mt-2">{t("review")}</p>
          <dl className="mt-4 max-w-[44rem] divide-y divide-line">
            {settings.map(([name, setting]) => (
              <div key={name} className="grid gap-x-6 py-2 sm:grid-cols-[14rem_1fr]">
                <dt className="font-semibold">{name}</dt>
                <dd>{setting}</dd>
              </div>
            ))}
          </dl>
          <p className="mt-6">{t("belief")}</p>
        </section>
      </div>
    </>
  );
}
