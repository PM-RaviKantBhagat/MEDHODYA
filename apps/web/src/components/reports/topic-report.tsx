"use client";

import { useLocale, useTranslations } from "next-intl";
import type { ReactNode } from "react";
import { Citation } from "@/components/library/passage";
import { Graha } from "@/components/sky/graha";
import type { AppliedRule, Statement, TopicReport } from "@/lib/api";

const LEVELS = { 1: "", 2: "pl-6 sm:pl-10", 3: "pl-12 sm:pl-20" } as const;

/** One report, in full on its own page, or folded into an answer of the Companion. */
export function TopicReportView({ report, full = false }: { report: TopicReport; full?: boolean }) {
  const t = useTranslations("report");
  const tKundli = useTranslations("kundli");
  const name = useNames(report);
  const { placements, houses, rules, evidence, periods, transits, review, conventions, match } = report;
  const moon = placements.find((p) => p.planet === "moon");
  const running = periods.filter((p) => p.running);
  const Head = full ? "h2" : "h3";
  const head = full ? "text-2xl" : "text-xl font-bold";

  const fold = (title: string, children: ReactNode, on?: TopicReport["topic"][]) => (
    <details open={full || on?.includes(report.topic)} className="border-t border-line py-3 last:border-b">
      <summary className="py-1 text-lg font-semibold text-haldi">{title}</summary>
      <div className="pt-3 pb-4">{children}</div>
    </details>
  );

  return (
    <div className="flex flex-col gap-8" data-report={report.topic} data-review={review.status}>
      <section>
        <Head className={head}>{t("found")}</Head>
        <ul className="mt-3 flex max-w-[62ch] list-disc flex-col gap-1.5 pl-5 text-lg marker:text-haldi">
          <li>
            {report.lagna ? t("lagna", { sign: name.sign(report.lagna) }) : t("noLagna")}{" "}
            {moon?.sign ? t("moon", { sign: name.sign(moon.sign), star: moon.nakshatra ? name.star(moon.nakshatra) : tKundli("notSettled") }) : t("moonOpen")}
          </li>
          {running.length > 0 && (
            <li>{t("running", { periods: running.map((p) => `${name.planet(p.lord)} ${name.level(p.level)}`).join(", "), until: name.date(running.at(-1)!.end) })}</li>
          )}
          {report.topic === "navamsha" && (
            <>
              <li>{report.lagna_d9 ? t("lagnaD9", { sign: name.sign(report.lagna_d9) }) : t("noLagnaD9")}</li>
              <li>{t("inD9", { list: placements.map((p) => t("transit", { planet: name.planet(p.planet), sign: p.d9 ? name.sign(p.d9) : tKundli("manyPossible") })).join("; ") })}</li>
            </>
          )}
          {houses.map((h) => (
            <li key={h.house}>
              {t("house", { house: h.house, sign: name.sign(h.sign), lord: name.planet(h.lord) })}{" "}
              {h.occupants.length > 0 ? t("holds", { planets: h.occupants.map(name.planet).join(", ") }) : t("empty")}
            </li>
          ))}
          {match && <li>{match.lowest === match.highest ? t("match", { points: match.lowest }) : t("matchRange", { low: match.lowest, high: match.highest })}</li>}
        </ul>
      </section>

      <section>
        <Head className={head}>{t("meaning")}</Head>
        {report.interpretation.length > 0 ? (
          <div className="mt-3 grid gap-6 sm:grid-cols-2">
            <Said title={t("supporting")} said={report.supporting} report={report} />
            <Said title={t("conflicting")} said={report.conflicting} report={report} />
            <Said title={t("neither")} said={report.interpretation.filter((s) => s.mark === "plain")} report={report} />
          </div>
        ) : null}
        <p className="note mt-3 max-w-[62ch]">{t(`review.${review.status}`, { approved: review.approved, waiting: review.waiting })}</p>
        {review.reviewers.length > 0 && <p className="mt-2 text-sm">{t("reviewers", { names: review.reviewers.join(", ") })}</p>}
      </section>

      <div>
        {periods.length > 0 &&
          fold(
            t("periods"),
            <>
              <ul className="max-w-[44rem] divide-y divide-line">
                {periods.map((p) => (
                  <li key={p.level + p.start} className={`flex flex-wrap items-center gap-x-3 py-2 [&>svg]:size-7 ${LEVELS[p.level]}`}>
                    <Graha planet={p.lord} />
                    <span className="font-semibold">
                      {name.planet(p.lord)} <span className="text-sm font-normal text-soft">{name.level(p.level)}</span>
                    </span>
                    {p.running && <span className="rounded-full bg-haldi px-3 pt-0.5 text-sm font-semibold text-ink">{tKundli("dasha.now")}</span>}
                    <span className="sm:ml-auto">{tKundli("dasha.dates", { start: name.date(p.start), end: name.date(p.end) })}</span>
                  </li>
                ))}
              </ul>
              <p className="mt-3 text-sm text-soft">{t("periodsNote")}</p>
            </>,
            ["dasha", "outlook", "timeline"],
          )}
        {transits.length > 0 && fold(t("transits"), <Transits report={report} />, ["transits"])}
        {fold(t("placements"), <Placements report={report} />, ["chart"])}
        {report.divisions.length > 0 && fold(t("divisions"), <Divisions report={report} />)}
        {rules.length > 0 &&
          fold(
            t("rules", { count: rules.length }),
            <>
              <p className="text-sm text-soft">{t("rulesNote")}</p>
              <ul className="mt-3 divide-y divide-line">
                {rules.map((r, i) => (
                  <li key={r.id + i} className="py-3">
                    <p className="font-semibold">{name.rule(r)}</p>
                    <p className="text-sm text-soft">
                      {[t("ruleSource", { source: r.source, verse: r.verse }), name.status(r), !r.certain && t("maybe")].filter(Boolean).join(" · ")}
                    </p>
                    {r.approved && r.exceptions.map((e) => <p key={e} className="text-sm">{t("exception", { text: e })}</p>)}
                    {r.page_url && (
                      <a href={r.page_url} className="link text-sm" target="_blank" rel="noreferrer">
                        {t("openPage")}
                      </a>
                    )}
                  </li>
                ))}
              </ul>
            </>,
          )}
        {evidence.length > 0 &&
          fold(
            t("evidence"),
            <>
              <p className="text-sm text-soft">{t("evidenceNote")}</p>
              <ul className="mt-4 flex flex-col gap-6">
                {evidence.map((e) => (
                  <li key={e.page_url + e.text.slice(0, 20)}>
                    <blockquote lang="en" className="max-w-[62ch] whitespace-pre-line">
                      {e.text}
                    </blockquote>
                    <Citation book={e.book} page={e.page} url={e.page_url} />
                  </li>
                ))}
              </ul>
            </>,
          )}
        {fold(
          t("limitsTitle"),
          <ul className="flex max-w-[62ch] list-disc flex-col gap-2 pl-5">
            {report.limits.map((l) => (
              <li key={l}>{t(`limits.${l}`)}</li>
            ))}
            {report.birth.shift_days !== null && <li>{tKundli("dasha.shift", { days: Math.ceil(report.birth.shift_days) })}</li>}
          </ul>,
        )}
        {fold(
          t("calculation"),
          <dl className="grid max-w-[62ch] gap-x-6 gap-y-2 text-sm sm:grid-cols-[12rem_1fr] [&_dt]:text-soft">
            <dt>{t("time")}</dt>
            <dd>
              {report.birth.uncertainty_minutes
                ? t("roughBy", { minutes: report.birth.uncertainty_minutes })
                : tKundli(report.birth.accuracy)}
            </dd>
            <dt>{tKundli("settings.ayanamsa")}</dt>
            <dd>{tKundli("settings.ayanamsaValue", { degrees: `${conventions.ayanamsa_degrees.toFixed(4)}°` })}</dd>
            <dt>{tKundli("settings.houses")}</dt>
            <dd>{tKundli("settings.housesValue")}</dd>
            <dt>{tKundli("settings.nodes")}</dt>
            <dd>{tKundli("settings.nodesValue")}</dd>
            {conventions.dasha_year_days && (
              <>
                <dt>{t("dashaYear")}</dt>
                <dd>{t("days", { days: conventions.dasha_year_days })}</dd>
              </>
            )}
            <dt>{t("timezone")}</dt>
            <dd>{conventions.timezone}</dd>
            <dt>{tKundli("settings.versions")}</dt>
            <dd>
              {tKundli("settings.versionsValue", {
                engine: conventions.engine_version,
                convention: conventions.convention_version,
                ephemeris: conventions.ephemeris_version,
                tz: conventions.timezone_database_version,
              }).concat(", ", report.report_version)}
            </dd>
            <dt>{t("calculatedAt")}</dt>
            <dd>{name.moment(conventions.calculated_at)}</dd>
            <dt>{t("hash")}</dt>
            <dd className="break-all">{conventions.input_hash}</dd>
          </dl>,
        )}
      </div>
    </div>
  );
}

/** Names of planets, signs, stars, dates and rules in the reader's language. */
export function useNames(report?: Pick<TopicReport, "conventions">) {
  const t = useTranslations();
  const locale = useLocale();
  const signs = t.raw("kundli.signs") as string[];
  const stars = t.raw("kundli.nakshatras") as string[];
  const levels = t.raw("kundli.dasha.levels") as string[];
  const zone = report?.conventions.timezone ?? "Asia/Kolkata";
  const day = new Intl.DateTimeFormat(`${locale}-IN`, { timeZone: zone, day: "numeric", month: "short", year: "numeric" });
  const clock = new Intl.DateTimeFormat(`${locale}-IN`, { timeZone: zone, dateStyle: "medium", timeStyle: "short" });
  const planet = (p: AppliedRule["planets"][number]) => t(`kundli.planets.${p}`);
  const sign = (n: number) => signs[n - 1] ?? "";
  const star = (n: number) => stars[n - 1] ?? "";
  return {
    planet,
    sign,
    star,
    level: (n: 1 | 2 | 3) => levels[n - 1] ?? "",
    date: (at: string) => day.format(new Date(at)),
    moment: (at: string) => clock.format(new Date(at)),
    status: (r: Pick<AppliedRule, "status">) => t(`review.status.${r.status}`),
    /** Where in the chart a rule applies: "Jupiter in the 10th house". */
    rule: ({ kind, planets, number }: { kind: string; planets: AppliedRule["planets"]; number: number | null }): string => {
      const [one, other] = planets;
      const first = one ? planet(one) : "";
      if (kind.startsWith("yoga.")) {
        const key = kind.slice(5) as "hamsa";
        return t.has(`yogas.list.${key}.name`) ? t(`yogas.list.${key}.name`) : key;
      }
      if (kind.startsWith("work.")) return t("report.work", { planet: first });
      if (kind === "dasha") return t("report.dasha", { planet: first });
      if (kind === "rising") return t("readings.where.rising", { sign: sign(number ?? 1) });
      if (kind === "star") return t("readings.where.star", { star: star(number ?? 1) });
      if (kind === "seventh") return t("readings.where.seventh");
      if (kind === "with" && other) return t("readings.where.with", { one: first, other: planet(other) });
      if (kind === "house" && number) return t("readings.where.house", { planet: first, house: number });
      return t("readings.where.sign", { planet: first, sign: sign(number ?? 12) }); // 20.8: Venus in Pisces, any house
    },
  };
}

function Said({ title, said, report }: { title: string; said: Statement[]; report: TopicReport }) {
  const name = useNames(report);
  if (said.length === 0) return null;
  const rules = new Map(report.rules.map((r) => [r.id, r]));
  return (
    <div>
      <p className="font-bold">{title}</p>
      <ul className="mt-1 flex flex-col gap-2">
        {said.map((s, i) => {
          const rule = rules.get(s.rule);
          return (
            <li key={i}>
              <span className="block first-letter:uppercase">{s.text}</span>
              {rule && (
                <span className="block text-sm text-soft">
                  {[name.rule(rule), rule.source, rule.verse].join(" · ")}
                </span>
              )}
            </li>
          );
        })}
      </ul>
    </div>
  );
}

function Placements({ report }: { report: TopicReport }) {
  const t = useTranslations("kundli");
  const tReport = useTranslations("report");
  const name = useNames(report);
  const sign = (n: number | null) => (n ? name.sign(n) : t("manyPossible"));
  return (
    <div className="overflow-x-auto" tabIndex={0} role="group" aria-label={tReport("placements")}>
      <table className="positions">
        <thead>
          <tr>
            {[t("planet"), t("sign"), t("house"), t("nakshatra"), "D9", "D10"].map((h) => (
              <th key={h} scope="col">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {report.placements.map((p) => (
            <tr key={p.planet}>
              <th scope="row">
                {name.planet(p.planet)} {p.retrograde && <span className="text-sm font-normal text-soft">{t("retrograde")}</span>}
              </th>
              <td>{sign(p.sign)}</td>
              <td>{p.house ?? "–"}</td>
              <td>{p.nakshatra ? name.star(p.nakshatra) : t("manyPossible")}</td>
              <td>{sign(p.d9)}</td>
              <td>{sign(p.d10)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

const varga = (n: number) => `D${n}`;

function Divisions({ report }: { report: TopicReport }) {
  const t = useTranslations("report");
  const tKundli = useTranslations("kundli");
  const name = useNames(report);
  const { divisions, divisions_withheld: withheld } = report;
  return (
    <>
      <div className="overflow-x-auto" tabIndex={0} role="group" aria-label={t("divisions")}>
        <table className="positions">
          <thead>
            <tr>
              <td />
              {divisions.map((d) => (
                <th key={d.division} scope="col">
                  {varga(d.division).concat(d.sensitive ? "*" : "")}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            <tr>
              <th scope="row">{tKundli("lagna")}</th>
              {divisions.map((d) => (
                <td key={d.division}>{name.sign(d.ascendant)}</td>
              ))}
            </tr>
            {report.placements.map(({ planet }) => (
              <tr key={planet}>
                <th scope="row">{name.planet(planet)}</th>
                {divisions.map((d) => (
                  <td key={d.division}>{name.sign(d.planets[planet])}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mt-3 text-sm text-soft">
        {divisions.some((d) => d.sensitive) && `${t("sensitive")} `}
        {withheld.length > 0 && t("divisionsWithheld", { list: withheld.map(varga).join(", ") })}
      </p>
    </>
  );
}

function Transits({ report }: { report: TopicReport }) {
  const t = useTranslations("report");
  const name = useNames(report);
  const moments = [...new Set(report.transits.map((x) => x.at))];
  return (
    <>
      <p className="text-sm text-soft">{t("transitsNote")}</p>
      {moments.map((at) => (
        <div key={at} className="mt-4">
          <p className="font-semibold">{name.date(at)}</p>
          <ul className="mt-1 grid gap-x-8 sm:grid-cols-2">
            {report.transits
              .filter((x) => x.at === at)
              .map((x) => (
                <li key={x.planet} className="py-0.5">
                  {t("transit", { planet: name.planet(x.planet), sign: name.sign(x.sign) })}
                  {x.from_moon && <span className="text-sm text-soft"> {t("fromMoon", { house: x.from_moon })}</span>}
                </li>
              ))}
          </ul>
        </div>
      ))}
    </>
  );
}
