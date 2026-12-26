"use client";

import { useLocale, useTranslations } from "next-intl";
import { useEffect, useRef, type ReactNode } from "react";
import { Problem } from "@/components/form";
import { Citation } from "@/components/library/passage";
import { Graha } from "@/components/sky/graha";
import type { Locale } from "@/i18n/routing";
import { api, AREAS, type Area, type Birth, type Planet, type ReadingPassage, type ReadingPeriod, type ReadingPoint, type ReadingReport, type Seven } from "@/lib/api";
import { useAction } from "@/lib/use-action";
import { useLoaded } from "./use-loaded";

export type Said = ReadingPoint & { from: ReadingPassage };

/** Only the periods that run now, or all of them. */
export type Shown = "now" | "all" | "none";

/** What the old books say of one chart. The API matches and words everything; this page only groups it. */
export function Readings({ birth, title, intro, areas = AREAS, periods = "now", planets, trades = false, level = 2, onReport }: {
  birth: Birth;
  title: string;
  intro: string;
  areas?: readonly Area[];
  periods?: Shown;
  /** Keep only passages about these planets, those in the 7th house, and the Lagna. */
  planets?: readonly Planet[];
  /** Name the kinds of work chapter 10 gives to each period's planet. */
  trades?: boolean;
  level?: 2 | 3;
  /** Hands the report to the page once it is here. */
  onReport?: (report: ReadingReport) => void;
}) {
  const t = useTranslations("readings");
  const locale = useLocale() as Locale;
  const action = useAction();
  const [report, load] = useLoaded(async () => {
    const loaded = await api.readings(birth, locale);
    onReport?.(loaded);
    return loaded;
  }, action);
  const started = useRef(false);

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    load();
  }, [load]);

  const Title = level === 2 ? "h2" : "h3";
  return (
    <section className="max-w-[64rem]" data-readings={report ? "ready" : "loading"}>
      <Title>{report?.withheld ? t("withheld.title") : title}</Title>
      {report && !report.withheld && (
        <>
          <p className="mt-2 max-w-[70ch]">{intro}</p>
          <p className="note mt-4 max-w-[70ch]">{t("care")}</p>
        </>
      )}
      {report?.withheld ? (
        <Withheld report={report} planets={planets} />
      ) : report ? (
        <Report report={report} areas={areas} shown={periods} planets={planets} trades={trades} timezone={birth.timezone} level={level} />
      ) : action.error ? (
        <div className="mt-4 flex flex-col items-start gap-3">
          <Problem action={action} />
          <button type="button" className="button button-quiet" onClick={load}>
            {t("again")}
          </button>
        </div>
      ) : (
        <p className="mt-4" role="status">
          {t("loading")}
        </p>
      )}
    </section>
  );
}

function concerning(report: ReadingReport, planets?: readonly Planet[]) {
  return report.passages.filter(
    (p) => !planets || p.kind === "rising" || p.kind === "seventh" || (p.kind === "house" && p.number === 7) || p.planets.some((name) => planets.includes(name)),
  );
}

/** Before a Jyotishi approves the rules: which places in the chart the book speaks of, and on which pages. */
function Withheld({ report, planets }: { report: ReadingReport; planets?: readonly Planet[] }) {
  const t = useTranslations("readings");
  const where = useWhere();
  const about = concerning(report, planets);
  return (
    <div data-withheld>
      <p className="note mt-4 max-w-[70ch]">{t("withheld.why")}</p>
      {!report.has_birth_time && <p className="mt-4 max-w-[70ch]">{t("noTime")}</p>}
      <details className="mt-4">
        <summary className="link w-fit py-2 text-lg">{t("withheld.places", { count: about.length })}</summary>
        <ul className="mt-3 divide-y divide-line border-y border-line">
          {about.map((p, i) => (
            <li key={i} className="flex flex-col gap-1 py-4">
              <p className="font-semibold">{where(p)}</p>
              {!p.certain && <p className="text-sm text-rose">{t("maybe")}</p>}
              {p.cited.map((c) => (
                <div key={c.verse}>
                  <p className="text-sm text-soft">{t("verse", { verse: c.verse })}</p>
                  <Citation book={report.book} page={c.page} url={c.page_url} />
                </div>
              ))}
            </li>
          ))}
        </ul>
      </details>
    </div>
  );
}

function Report({ report, areas, shown, planets, trades, timezone, level }: {
  report: ReadingReport;
  areas: readonly Area[];
  shown: Shown;
  planets?: readonly Planet[];
  trades: boolean;
  timezone: string;
  level: 2 | 3;
}) {
  const t = useTranslations("readings");
  const where = useWhere();
  const about = concerning(report, planets);
  const said = about.flatMap((from) => from.points.map((point): Said => ({ ...point, from })));
  const kept = areas.map((area) => ({ area, points: said.filter((s) => s.area === area) })).filter((a) => a.points.length > 0);
  const used = about.filter((p) => p.points.length === 0 || p.points.some((x) => areas.includes(x.area)));
  const Head = level === 2 ? "h3" : "h4";

  return (
    <>
      {!report.has_birth_time && <p className="mt-4 max-w-[70ch]">{t("noTime")}</p>}
      {shown !== "none" && (
        <Periods report={report} areas={areas} shown={shown} trades={trades} timezone={timezone} Head={Head} />
      )}
      <Head className="mt-10 text-2xl font-bold">{t("byArea")}</Head>
      <div className="mt-4 divide-y divide-line border-y border-line">
        {kept.map(({ area, points }) => (
          <AreaRow key={area} area={area} points={points} />
        ))}
      </div>
      <details className="mt-6">
        <summary className="link w-fit py-2 text-lg">{t("passages", { count: used.length })}</summary>
        <p className="mt-2 max-w-[70ch] text-sm text-soft">{t("passagesNote")}</p>
        <ul className="mt-3 divide-y divide-line border-y border-line">
          {used.map((p, i) => (
            <li key={i} className="flex flex-col gap-1 py-4">
              <p className="font-semibold">{where(p)}</p>
              <Share passage={p} hidden={report.hidden} />
              {p.quote && <q lang="en">{p.quote}</q>}
              {p.note && <p className="text-sm">{p.note}</p>}
              {p.partly && <p className="text-sm text-soft">{t("partly")}</p>}
              {p.cited.map((c) => (
                <div key={c.verse}>
                  <p className="text-sm text-soft">{t("verse", { verse: c.verse })}</p>
                  <Citation book={report.book} page={c.page} url={c.page_url} />
                </div>
              ))}
            </li>
          ))}
        </ul>
      </details>
      <p className="mt-5 max-w-[70ch] text-sm text-soft">{t("review")}</p>
    </>
  );
}

/** Where in the chart a passage applies, in words: "Jupiter in the 10th house". */
function useWhere() {
  const t = useTranslations("readings");
  const tKundli = useTranslations("kundli");
  const signs = tKundli.raw("signs") as string[];
  const stars = tKundli.raw("nakshatras") as string[];
  return (p: ReadingPassage) => {
    const planet = p.planets[0] ? tKundli(`planets.${p.planets[0]}`) : "";
    const n = p.number ?? 12; // 20.8 speaks of Venus in Pisces, whatever the house
    if (p.kind === "rising") return t("where.rising", { sign: signs[n - 1] ?? "" });
    if (p.kind === "star") return t("where.star", { star: stars[n - 1] ?? "" });
    if (p.kind === "seventh") return t("where.seventh");
    if (p.kind === "with") return t("where.with", { one: planet, other: tKundli(`planets.${p.planets[1]!}`) });
    if (p.kind === "house" && p.number) return t("where.house", { planet, house: n });
    return t("where.sign", { planet, sign: signs[n - 1] ?? "" });
  };
}

/** Which way the passages lean, by counting those whose effect comes. */
export function weigh(points: ReadingPoint[]) {
  const count = (mark: ReadingPoint["mark"]) => points.filter((p) => p.mark === mark && p.comes).length;
  const [good, hard] = [count("good"), count("hard")];
  const lean = good + hard === 0 ? "none" : good >= 2 * hard ? "good" : hard >= 2 * good ? "hard" : "mixed";
  return { good, hard, lean } as const;
}

function AreaRow({ area, points }: { area: Area; points: Said[] }) {
  const t = useTranslations("readings");
  const { good, hard, lean } = weigh(points);
  return (
    <div className="grid gap-x-8 gap-y-3 py-6 md:grid-cols-[13rem_1fr]" data-area={area}>
      <div>
        <p className="text-xl font-bold">{t(`areas.${area}`)}</p>
        <p className="mt-1 text-sm text-soft">{t(`lean.${lean}`)}</p>
        {good + hard > 0 && <p className="text-sm text-soft">{t("tally", { good, hard })}</p>}
      </div>
      <Lists points={points} />
    </div>
  );
}

/** Statements in favour, against and neither. The same words from several places are shown once, with each place. */
function Lists({ points, places = true }: { points: Said[]; places?: boolean }) {
  const t = useTranslations("readings");
  const where = useWhere();

  function place({ from, mark, comes }: Said): string {
    const share = mark === "plain" ? null : from[mark];
    const amount = !comes ? t("none") : share && share !== "as_given" ? t(`share.${share}`) : null;
    return [where(from), amount, from.certain ? null : t("maybe")].filter(Boolean).join(" · ");
  }

  const list = (mark: ReadingPoint["mark"]): ReactNode => {
    const byText = new Map<string, Said[]>();
    for (const p of points) if (p.mark === mark) byText.set(p.text, [...(byText.get(p.text) ?? []), p]);
    if (byText.size === 0) return null;
    return (
      <div key={mark}>
        <p className={`text-sm font-bold ${mark === "good" ? "text-haldi" : mark === "hard" ? "text-rose" : "text-soft"}`}>{t(`marks.${mark}`)}</p>
        <ul className="mt-1 flex flex-col gap-2">
          {[...byText].map(([text, same]) => (
            <li key={text}>
              <span className="block first-letter:uppercase">{text}</span>
              {places &&
                same.map((p, i) => (
                  <span key={i} className="block text-sm text-soft">
                    {place(p)}
                  </span>
                ))}
            </li>
          ))}
        </ul>
      </div>
    );
  };
  return <div className="grid gap-x-8 gap-y-4 sm:grid-cols-2">{(["good", "hard", "plain"] as const).map(list)}</div>;
}

/** Verse 20.11: how much of the good and hard effects of a house comes. */
function Share({ passage, hidden }: { passage: ReadingPassage; hidden: string[] }) {
  const t = useTranslations("readings");
  const planet = passage.planets[0];
  return (
    <>
      {!passage.certain && <p className="text-sm text-rose">{t("maybe")}</p>}
      {passage.kind === "house" && passage.standing && passage.good && passage.hard && (
        <p className="text-sm">
          {planet && hidden.includes(planet) ? t("hidden") : t(`standing.${passage.standing}`)}{" "}
          {passage.good === "as_given" ? t("asGiven") : t("shares", { good: t(`share.${passage.good}`), hard: t(`share.${passage.hard as Exclude<typeof passage.hard, "as_given">}`) })}
        </p>
      )}
    </>
  );
}

function Periods({ report, areas, shown, trades, timezone, Head }: {
  report: ReadingReport;
  areas: readonly Area[];
  shown: Shown;
  trades: boolean;
  timezone: string;
  Head: "h3" | "h4";
}) {
  const t = useTranslations("readings");
  const tKundli = useTranslations("kundli");
  const locale = useLocale();
  const levels = tKundli.raw("dasha.levels") as string[];
  const format = new Intl.DateTimeFormat(`${locale}-IN`, { timeZone: timezone, day: "numeric", month: "short", year: "numeric" });
  const dates = (p: ReadingPeriod) => tKundli("dasha.dates", { start: format.format(new Date(p.start)), end: format.format(new Date(p.end)) });
  const pick = (all: ReadingPeriod[]) => (shown === "all" ? all : all.filter((p) => p.running));
  const mahas = pick(report.periods);
  if (mahas.length === 0) return null;

  const line = (p: ReadingPeriod, depth: 0 | 1) => (
    <summary className="dasha-line">
      <Graha planet={p.lord} />
      <span className="font-semibold">
        {tKundli(`planets.${p.lord}`)} <span className="text-sm font-normal text-soft">{levels[depth]}</span>
      </span>
      <span>{dates(p)}</span>
      {p.running && <span className="inline-block rounded-full bg-haldi px-3 pt-0.5 text-sm font-semibold text-ink">{tKundli("dasha.now")}</span>}
    </summary>
  );
  return (
    <>
      <Head className="mt-10 text-2xl font-bold">{t(shown === "all" ? "periods" : "periodNow")}</Head>
      <p className="mt-2 max-w-[70ch]">{t("periodsIntro")}</p>
      <ul className="dasha">
        {mahas.map((maha) => (
          <li key={maha.start} data-period={maha.lord}>
            <details open={maha.running}>
              {line(maha, 0)}
              <div className="px-4 pt-3 pb-6">
                <PeriodSays period={maha} report={report} areas={areas} trades={trades} />
                {pick(maha.periods).length > 0 && (
                  <ul className="mt-6 border-l-2 border-line pl-3 sm:pl-5">
                    {pick(maha.periods).map((antar) => (
                      <li key={antar.start}>
                        <details open={antar.running && shown === "now"}>
                          {line(antar, 1)}
                          <div className="px-2 pt-3 pb-5">
                            <PeriodSays period={antar} report={report} areas={areas} trades={trades} />
                          </div>
                        </details>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </details>
          </li>
        ))}
      </ul>
      <p className="mt-3 max-w-[70ch] text-sm text-soft">{t("periodsSource")}</p>
    </>
  );
}

/** What the book gives for a period of this planet, and what the planet's own places in the chart add to it. */
export function periodPoints(lord: Planet, report: ReadingReport, areas: readonly Area[] = AREAS) {
  const ruler = report.rulers[lord];
  const lords = lord === "rahu" || lord === "ketu" ? (ruler?.companions ?? []) : [lord];
  const wanted = (p: ReadingPassage) => p.points.filter((x) => areas.includes(x.area)).map((x): Said => ({ ...x, from: p }));
  return {
    lords,
    // 8.20: what a planet gives by house, sign and company comes in its own period.
    own: report.passages.filter((p) => p.kind !== "star" && p.planets.some((name) => lords.includes(name))).flatMap(wanted),
    brings: ruler?.dasha
      ? wanted(ruler.dasha).filter((x) => x.mark === "plain" || (ruler.kind !== "good" && ruler.kind !== "hard") || x.mark === ruler.kind)
      : [],
  };
}

function PeriodSays({ period, report, areas, trades }: { period: ReadingPeriod; report: ReadingReport; areas: readonly Area[]; trades: boolean }) {
  const t = useTranslations("readings");
  const tKundli = useTranslations("kundli");
  const tWork = useTranslations("reports.career.book");
  const locale = useLocale();
  const { lord } = period;
  const ruler = report.rulers[lord];
  if (!ruler) return <p>{t("noHouses")}</p>; // Rahu or Ketu, when the birth time leaves the houses open
  const planet = tKundli(`planets.${lord}`);
  const and = new Intl.ListFormat(locale, { type: "conjunction" });
  const houses = t.raw("houses") as string[];
  const { lords, own, brings } = periodPoints(lord, report, areas);

  return (
    <div className="flex flex-col gap-4">
      {ruler.kind && (
        <p className="max-w-[70ch]">
          <strong>{t(`kind.${ruler.kind}.name`)}</strong> {t(`kind.${ruler.kind}.why`, { planet })}
          {!ruler.kind_certain && ` ${t("maybe")}`}
        </p>
      )}
      {brings.length > 0 && (
        <div>
          <p className="mb-2 font-semibold">{t("brings")}</p>
          <Lists points={brings} places={false} />
          {ruler.dasha?.cited.map((c) => (
            <div key={c.verse} className="mt-2">
              <Citation book={report.book} page={c.page} url={c.page_url} />
            </div>
          ))}
        </div>
      )}
      {trades && lord !== "rahu" && lord !== "ketu" && (
        <p className="max-w-[70ch]">{t("trade", { planet, work: tWork(`trade.${lord as Seven}`) })}</p>
      )}
      {ruler.tone && (
        <p className="max-w-[70ch]">
          <strong>{t(`tone.${ruler.tone}`)}</strong>{" "}
          {t("owns", { planet, houses: and.format(ruler.houses.map(String)) })}{" "}
          {ruler.reasons.map((reason) => t(`reasons.${reason}`)).join(" ")}
        </p>
      )}
      {!ruler.kind && ruler.houses[0] && (
        <p className="max-w-[70ch]">
          {t("node", { planet, house: ruler.houses[0], about: houses[ruler.houses[0] - 1] ?? "" })}{" "}
          {ruler.companions.length > 0
            ? t("nodeWith", { planets: and.format(ruler.companions.map((p) => tKundli(`planets.${p}`))) })
            : t("nodeAlone")}
        </p>
      )}
      {own.length > 0 && (
        <div>
          <p className="mb-2 font-semibold">{t("own", { planet: and.format(lords.map((p) => tKundli(`planets.${p}`))) })}</p>
          <Lists points={own} />
        </div>
      )}
    </div>
  );
}
