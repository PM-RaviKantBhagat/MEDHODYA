"use client";

import { useLocale, useTranslations } from "next-intl";
import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { Field, Problem, Select } from "@/components/form";
import { BirthForm } from "@/components/kundli/birth-form";
import { Citation } from "@/components/library/passage";
import { useNames } from "@/components/reports/topic-report";
import type { Locale } from "@/i18n/routing";
import { api, type PageText, type RuleAction, type RuleLine, type RuleRecord, type RuleStatus } from "@/lib/api";
import { useAction } from "@/lib/use-action";

/** What scripts/apply_review.py reads. `by` is filled in from the reviewer's own entry. */
type Decision = { rule: string; digest: string; action: RuleAction; by: string; at: string; note: string; points?: RuleLine[]; exception?: string; conflicts?: string[] };
type Desk = Awaited<ReturnType<typeof api.reviewDesk>>;

const STATUSES: RuleStatus[] = ["candidate", "evidence_verified", "expert_review", "approved", "active", "rejected", "revoked"];
const ACTIONS: RuleAction[] = ["start_review", "approve", "activate", "reject", "revoke", "edit", "add_exception", "flag_conflict", "note"];
/** An approved rule can only be withdrawn or noted: new words need a new approval. Others may take several steps in one file. */
const possible = (status: RuleStatus): RuleAction[] =>
  status === "active" ? ["revoke", "note"] : status === "approved" ? ["activate", "revoke", "note"] : ACTIONS;
const NEEDS_NOTE: RuleAction[] = ["reject", "revoke", "note"];
const PAGE = 25;

/** Reads the rules and collects decisions. It changes nothing: the file it makes is checked and applied by a person. */
export function Desk() {
  const t = useTranslations("review");
  const locale = useLocale() as Locale;
  const name = useNames();
  const loading = useAction();
  const trying = useAction();
  const [desk, setDesk] = useState<Desk | null>(null);
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState<RuleStatus | "">("");
  const [met, setMet] = useState<string[] | null>(null);
  const [most, setMost] = useState(PAGE);
  const [picked, setPicked] = useState<string | null>(null);
  const [by, setBy] = useState("");
  const [decisions, setDecisions] = useState<Decision[]>([]);
  const started = useRef(false);

  const load = () => void loading.run(async () => setDesk(await api.reviewDesk()));
  useEffect(() => {
    if (started.current) return;
    started.current = true;
    load();
  });

  const title = (r: RuleRecord) =>
    name.rule({ kind: r.condition.kind ?? (r.condition.rule.includes(".") ? r.condition.rule : `yoga.${r.condition.rule}`), planets: r.condition.planets ?? [], number: r.condition.number ?? null });
  const label = (r: RuleRecord) => (r.condition.kind || r.id.startsWith("yoga.") ? title(r) : (r.condition[locale] ?? r.id));

  const listed = useMemo(() => {
    const words = search.toLowerCase().split(/\s+/).filter(Boolean);
    return (desk?.rules ?? []).filter((r) => {
      const all = `${r.id} ${r.edition.title} ${r.passages.map((p) => p.verse).join(" ")} ${r.interpretation.map((l) => `${l.en} ${l.hi}`).join(" ")}`.toLowerCase();
      return (!status || r.status === status) && (!met || met.includes(r.id)) && words.every((w) => all.includes(w));
    });
  }, [desk, search, status, met]);

  function download() {
    const url = URL.createObjectURL(new Blob([JSON.stringify(decisions.map((d) => ({ ...d, by })), null, 2)], { type: "application/json" }));
    Object.assign(document.createElement("a"), { href: url, download: "medhodya-review.json" }).click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  const rule = desk?.rules.find((r) => r.id === picked);
  return (
    <div className="page flex flex-col gap-10 pt-6">
      <header>
        <h1 className="text-[clamp(2rem,1.6rem+2vw,3rem)]">{t("title")}</h1>
        <p className="mt-3 text-lg">{t("intro")}</p>
        {desk && (
          <p className="note mt-4 max-w-[62ch]">
            {desk.reviewers.length === 0 ? t("noReviewers") : t("reviewers", { names: desk.reviewers.join(", ") })}{" "}
            {t("traditionsShown", { names: desk.traditions.map((x) => t(`traditions.${x as "parashari"}`)).join(", ") })}
          </p>
        )}
      </header>
      {!desk ? (
        <div className="flex flex-col items-start gap-3">
          <Problem action={loading} />
          {loading.error ? (
            <button type="button" className="button button-quiet" onClick={load}>
              {t("again")}
            </button>
          ) : (
            <p role="status">{t("loading")}</p>
          )}
        </div>
      ) : (
        <>
          <section aria-label={t("rules")} className="grid gap-10 lg:grid-cols-[22rem_minmax(0,1fr)]">
            <div className="flex flex-col gap-5">
              <Field label={t("search")} value={search} onChange={(e) => setSearch(e.target.value)} />
              <Select label={t("byStatus")} value={status} onChange={(e) => setStatus(e.target.value as RuleStatus | "")}>
                <option value="">{t("any")}</option>
                {STATUSES.map((s) => (
                  <option key={s} value={s}>
                    {t(`status.${s}`)}
                  </option>
                ))}
              </Select>
              <details className="notice">
                <summary className="font-bold text-haldi">{t("try")}</summary>
                <p className="mt-3 mb-5">{t("tryNote")}</p>
                <BirthForm action={trying} onPhase={() => {}} submitLabel={t("trySubmit")} onSubmit={async ({ birth }) => setMet(await api.rulesMet(birth))} />
              </details>
              {met && (
                <button type="button" className="link w-fit" onClick={() => setMet(null)}>
                  {t("tryClear")}
                </button>
              )}
              <p role="status" className="font-semibold">
                {t("count", { count: listed.length })}
              </p>
              <ul className="divide-y divide-line border-y border-line">
                {listed.slice(0, most).map((r) => (
                  <li key={r.id}>
                    <button type="button" className={`w-full px-3 py-2.5 text-left hover:bg-raised ${r.id === picked ? "bg-raised" : ""}`} aria-pressed={r.id === picked} onClick={() => setPicked(r.id)}>
                      <span className="block font-semibold">{label(r)}</span>
                      <span className="block text-sm text-soft">
                        {[r.edition.title, r.passages[0]?.verse !== r.edition.title && r.passages[0]?.verse, t(`status.${r.status}`)].filter(Boolean).join(", ")}
                      </span>
                    </button>
                  </li>
                ))}
              </ul>
              {listed.length > most && (
                <button type="button" className="button button-quiet" onClick={() => setMost(most + PAGE)}>
                  {t("more")}
                </button>
              )}
            </div>
            <div aria-live="polite">
              {rule ? <Sheet key={rule.id} rule={rule} title={label(rule)} onDecide={(d) => setDecisions((all) => [...all, d])} /> : <p className="text-lg text-soft">{t("pick")}</p>}
            </div>
          </section>

          <section className="border-t border-line pt-8">
            <h2 className="text-2xl">{t("decisions", { count: decisions.length })}</h2>
            <p className="mt-2">{t("decisionsNote")}</p>
            {decisions.length > 0 && (
              <>
                <ol className="mt-4 max-w-[62ch] divide-y divide-line border-y border-line">
                  {decisions.map((d, i) => (
                    <li key={i} className="flex flex-wrap items-baseline justify-between gap-x-4 py-2">
                      <span>
                        <b>{t(`actions.${d.action}`)}</b> {d.rule} {d.note && <span className="text-soft">{d.note}</span>}
                      </span>
                      <button type="button" className="link text-sm" onClick={() => setDecisions(decisions.filter((_, n) => n !== i))}>
                        {t("drop")}
                      </button>
                    </li>
                  ))}
                </ol>
                <form
                  className="mt-6 flex max-w-[24rem] flex-col items-start gap-4 [&>div]:w-full"
                  onSubmit={(e) => {
                    e.preventDefault();
                    download();
                  }}
                >
                  <Field label={t("by")} hint={t("byHint")} required pattern="[a-z0-9\-]+" value={by} onChange={(e) => setBy(e.target.value)} />
                  <button className="button">{t("download")}</button>
                </form>
              </>
            )}
          </section>
        </>
      )}
    </div>
  );
}

function Sheet({ rule, title, onDecide }: { rule: RuleRecord; title: string; onDecide: (decision: Decision) => void }) {
  const t = useTranslations("review");
  const locale = useLocale();
  const pages = useAction();
  const [found, setFound] = useState<Awaited<ReturnType<typeof api.reviewPages>> | null>(null);
  const started = useRef(false);
  useEffect(() => {
    if (started.current) return;
    started.current = true;
    void pages.run(async () => setFound(await api.reviewPages(rule.id)));
  });
  const row = (label: string, value: ReactNode) =>
    value ? (
      <>
        <dt className="text-soft">{label}</dt>
        <dd>{value}</dd>
      </>
    ) : null;
  const date = new Intl.DateTimeFormat(`${locale}-IN`, { dateStyle: "medium", timeStyle: "short" });

  return (
    <article className="flex flex-col gap-8" data-rule={rule.id}>
      <header>
        <h2>{title}</h2>
        <p className="mt-1 text-soft">{rule.id}</p>
      </header>
      <dl className="grid gap-x-6 gap-y-2 sm:grid-cols-[13rem_1fr]">
        {row(t("statusLabel"), t(`status.${rule.status}`))}
        {row(t("shownLabel"), t(rule.shown_to_users ? "shownYes" : "shownNo"))}
        {row(t("tradition"), t(`traditions.${rule.tradition}`))}
        {row(t("condition"), rule.condition[locale as Locale])}
        {row(t("source"), [rule.edition.title, rule.edition.translator, rule.edition.year].filter(Boolean).join(", "))}
        {row(t("verse"), rule.passages.map((p) => p.verse).join("; "))}
        {row(t("supportLabel"), t(`support.${rule.support}`))}
        {row(t("partly"), rule.partly && t("partlyYes"))}
        {row(t("needsRules"), rule.needs_rules.join(", "))}
        {row(t("exceptions"), rule.exceptions.join(" "))}
        {row(t("contradictions"), rule.contradictions.join(" "))}
        {row(t("version"), rule.version)}
      </dl>

      <section>
        <h3 className="text-xl font-bold">{t("ours")}</h3>
        <ul className="mt-3 divide-y divide-line border-y border-line">
          {rule.interpretation.map((l, i) => (
            <li key={i} className="grid gap-x-6 py-2.5 sm:grid-cols-[6rem_1fr_1fr]">
              <span className="text-sm text-soft">{t(`marks.${l.mark}`)}</span>
              <span lang="en">{l.en}</span>
              <span lang="hi">{l.hi}</span>
            </li>
          ))}
        </ul>
      </section>

      <section>
        <h3 className="text-xl font-bold">{t("printed")}</h3>
        {rule.quote && (
          <p className="mt-2">
            {t("quote")} <q lang="en">{rule.quote}</q>
          </p>
        )}
        <Problem action={pages} />
        {found && <Texts texts={found.cited} none={t("noPage")} />}
      </section>
      {found && found.elsewhere.length > 0 && (
        <details>
          <summary className="link w-fit text-lg">{t("elsewhere")}</summary>
          <p className="mt-2 text-sm text-soft">{t("elsewhereNote")}</p>
          <Texts texts={found.elsewhere} none="" />
        </details>
      )}

      <section>
        <h3 className="text-xl font-bold">{t("history")}</h3>
        {rule.history.length === 0 ? (
          <p className="mt-2 text-soft">{t("noHistory")}</p>
        ) : (
          <ol className="mt-2 divide-y divide-line border-y border-line">
            {rule.history.map((h, i) => (
              <li key={i} className="py-2">
                <b>{t(`actions.${h.action}`)}</b> {[h.by, date.format(new Date(h.at))].join(", ")}
                <span className="block text-soft">{[h.note, h.exception, h.conflicts.join(", ")].filter(Boolean).join(" ")}</span>
              </li>
            ))}
          </ol>
        )}
      </section>
      <Decide rule={rule} onDecide={onDecide} />
    </article>
  );
}

function Texts({ texts, none }: { texts: PageText[]; none: string }) {
  if (texts.length === 0) return none ? <p className="mt-2 text-soft">{none}</p> : null;
  return texts.map((p, i) => (
    <figure key={i} className="mt-4">
      <blockquote lang="en" className="max-w-[62ch] whitespace-pre-line">
        {p.text}
      </blockquote>
      <figcaption className="mt-2">
        <Citation book={p.book} page={p.page} url={p.page_url} />
      </figcaption>
    </figure>
  ));
}

function Decide({ rule, onDecide }: { rule: RuleRecord; onDecide: (decision: Decision) => void }) {
  const t = useTranslations("review");
  const [action, setAction] = useState<RuleAction>(possible(rule.status)[0]!);
  const [note, setNote] = useState("");
  const [extra, setExtra] = useState("");
  const [points, setPoints] = useState(rule.interpretation);
  const [done, setDone] = useState(false);

  return (
    <form
      className="notice flex flex-col gap-5"
      onChange={() => setDone(false)}
      onSubmit={(e) => {
        e.preventDefault();
        onDecide({
          rule: rule.id, digest: rule.digest, action, by: "", at: new Date().toISOString(), note: note.trim(),
          ...(action === "edit" && { points }),
          ...(action === "add_exception" && { exception: extra.trim() }),
          ...(action === "flag_conflict" && { conflicts: extra.split(/[\s,]+/).filter(Boolean) }),
        });
        setNote("");
        setExtra("");
        setDone(true);
      }}
    >
      <h3 className="text-xl font-bold">{t("decide")}</h3>
      <Select label={t("action")} value={action} onChange={(e) => setAction(e.target.value as RuleAction)}>
        {possible(rule.status).map((a) => (
          <option key={a} value={a}>
            {t(`actions.${a}`)}
          </option>
        ))}
      </Select>
      {action === "edit" &&
        points.map((p, i) => (
          <fieldset key={i} className="grid gap-3 sm:grid-cols-2">
            <legend className="mb-1 text-sm text-soft">{t(`marks.${p.mark}`)}</legend>
            {(["en", "hi"] as const).map((lang) => (
              <Field key={lang} label={t(`line.${lang}`)} lang={lang} required value={p[lang]} onChange={(e) => setPoints(points.map((q, n) => (n === i ? { ...q, [lang]: e.target.value } : q)))} />
            ))}
          </fieldset>
        ))}
      {action === "add_exception" && <Field label={t("exceptionText")} required value={extra} onChange={(e) => setExtra(e.target.value)} />}
      {action === "flag_conflict" && <Field label={t("conflictIds")} required value={extra} onChange={(e) => setExtra(e.target.value)} />}
      <Field label={t("note")} required={NEEDS_NOTE.includes(action)} value={note} onChange={(e) => setNote(e.target.value)} />
      <div className="flex flex-wrap items-center gap-4">
        <button className="button">{t("add")}</button>
        <span role="status">{done && t("added")}</span>
      </div>
    </form>
  );
}
