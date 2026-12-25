"use client";

import { useTranslations } from "next-intl";
import { useState } from "react";
import { Citation, Passage } from "@/components/library/passage";
import { TopicReportView } from "@/components/reports/topic-report";
import { Link } from "@/i18n/navigation";
import { api, type Complaint, type Topic, type Turn } from "@/lib/api";
import type { Message } from "@/lib/device";

export function Asked({ question }: { question: string }) {
  const t = useTranslations("companion");
  return (
    <p className="ml-auto w-fit max-w-[34ch] rounded-3xl rounded-br-md bg-raised px-5 pt-3 pb-2 text-lg break-words">
      <span className="sr-only">{t("you")} </span>
      {question}
    </p>
  );
}

export function Paragraphs({ paragraphs }: { paragraphs: Turn["paragraphs"] }) {
  return paragraphs.map((p, i) => (
    <p key={i} className="mt-3 text-lg">
      {p.text} <span className="text-sm text-haldi">{p.cites.map((n) => `[${n}]`).join("")}</span>
    </p>
  ));
}

export function Answer({ message, last, busy, connected, offerAi, ask, onConnect, onAllowAi, onRate }: {
  message: Message;
  last: boolean;
  busy: boolean;
  connected: boolean;
  offerAi: boolean;
  ask: (question: string, topic?: Topic) => void;
  onConnect: () => void;
  onAllowAi: () => void;
  onRate: (helpful: boolean) => void;
}) {
  const t = useTranslations("companion");
  const { question, turn } = message;
  const { kind, title, text, paragraphs, sources, passages, related, report, topic, choices, open_page } = turn;
  const said =
    kind === "passages" || kind === "nothing" ? t(kind) : kind === "clarify" && topic ? t("needsChart", { topic: t(`topics.${topic}`) }) : kind === "clarify" ? t("which") : text;

  return (
    <article data-reply={kind}>
      <Asked question={question} />
      <h2 className="mt-6 text-2xl">{(kind !== "chart" && title) || (report ? t(`topics.${report.topic}`) : t("reply"))}</h2>
      {said && <p className={`mt-3 text-lg whitespace-pre-line ${kind === "help" ? "note" : ""}`}>{said}</p>}
      {paragraphs.length > 0 && (
        <>
          <Paragraphs paragraphs={paragraphs} />
          <p className="mt-3 text-sm text-soft">{t("ai.label")}</p>
        </>
      )}
      {report && (
        <div className="mt-6">
          <TopicReportView report={report} />
        </div>
      )}
      {turn.offer_chart && !(connected && !last) && (
        <button type="button" className="button mt-5" disabled={busy} onClick={connected ? () => ask(question, topic ?? undefined) : onConnect}>
          {t(connected ? "chart.answer" : "chart.title")}
        </button>
      )}
      {choices.length > 0 && last && (
        <ul className="reading-pick mt-5">
          {choices.map((c) => (
            <li key={c}>
              <button type="button" disabled={busy} onClick={() => ask(t(`topics.${c}`), c)}>
                {t(`topics.${c}`)}
              </button>
            </li>
          ))}
        </ul>
      )}
      {open_page && (
        <Link href={`/features/${open_page}`} className="button button-quiet mt-5">
          {t(`open.${open_page}`)}
        </Link>
      )}
      {passages.length > 0 && (
        <ol className="mt-6 divide-y divide-line border-y border-line">
          {passages.map((passage, i) => (
            <li key={i} className="py-6">
              <Passage passage={passage} />
            </li>
          ))}
        </ol>
      )}
      {kind === "passages" && offerAi && last && (
        <div className="notice mt-6">
          <p>{t("ai.offer")}</p>
          <button type="button" className="button button-quiet mt-4" disabled={busy} onClick={onAllowAi}>
            {t("ai.yes")}
          </button>
        </div>
      )}
      {sources.length > 0 && (
        <details className="mt-6 border-y border-line py-3">
          <summary className="py-1 text-lg font-semibold text-haldi">{t("sources", { count: sources.length })}</summary>
          {kind !== "ai" && <p className="mt-2 text-sm text-soft">{t("unreviewed")}</p>}
          <ol className="mt-4 flex list-decimal flex-col gap-5 pb-3 pl-6">
            {sources.map((source, i) => (
              <li key={i}>
                {source.text ? <q lang="en" className="whitespace-pre-line">{source.text}</q> : <span>{t("table")}</span>}
                <Citation book={source.book} page={source.page} url={source.page_url} />
              </li>
            ))}
          </ol>
        </details>
      )}
      {kind !== "help" && kind !== "clarify" && <Rate kind={kind} rated={message.helpful} onRate={onRate} />}
      {last && related.length > 0 && (
        <section className="mt-7">
          <h3 className="text-lg font-bold">{t("related")}</h3>
          <ul className="mt-2 flex flex-col items-start gap-1.5">
            {related.map((q) => (
              <li key={q}>
                <button type="button" className="link text-left disabled:text-soft" disabled={busy} onClick={() => ask(q)}>
                  {q}
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}
    </article>
  );
}

const COMPLAINTS: Complaint[] = ["wrong", "unclear", "source", "unsafe"];

/** Only the kind of answer and the choice are sent. A failure is not worth a message here. */
function Rate({ kind, rated, onRate }: { kind: Turn["kind"]; rated: boolean | undefined; onRate: (helpful: boolean) => void }) {
  const t = useTranslations("companion.rate");
  const [why, setWhy] = useState(false);
  const send = (helpful: boolean, reason: Complaint | null) => {
    void api.feedback(kind, helpful, reason).catch(() => {});
    onRate(helpful);
    setWhy(false);
  };
  if (rated !== undefined)
    return (
      <p role="status" className="mt-5 text-sm text-soft">
        {t("thanks")}
      </p>
    );
  return (
    <div role="group" aria-label={t("title")} className="mt-5 flex flex-wrap items-baseline gap-x-4 gap-y-1 text-sm">
      <span className="text-soft">{t(why ? "why" : "title")}</span>
      {why ? (
        COMPLAINTS.map((reason) => (
          <button key={reason} type="button" className="link" onClick={() => send(false, reason)}>
            {t(reason)}
          </button>
        ))
      ) : (
        <>
          <button type="button" className="link" onClick={() => send(true, null)}>
            {t("yes")}
          </button>
          <button type="button" className="link" onClick={() => setWhy(true)}>
            {t("no")}
          </button>
        </>
      )}
    </div>
  );
}
