"use client";

import { useLocale, useTranslations } from "next-intl";
import { useEffect, useRef, useState } from "react";
import { Field, Problem } from "@/components/form";
import { Citation, Passage } from "@/components/library/passage";
import { BirthForm } from "@/components/kundli/birth-form";
import { Readings } from "@/components/readings/readings";
import { Scene } from "@/components/sky/scene";
import { Link } from "@/i18n/navigation";
import type { Locale } from "@/i18n/routing";
import { api, type Area, type Birth, type Reply } from "@/lib/api";
import { useAction } from "@/lib/use-action";

type Turn = { question: string; reply: Reply };

/** The conversation is kept in this page only. Nothing is stored in the browser or on the server. */
export function CompanionChat() {
  const t = useTranslations();
  const locale = useLocale() as Locale;
  const action = useAction();
  const [question, setQuestion] = useState("");
  const [turns, setTurns] = useState<Turn[]>([]);
  const [ready, setReady] = useState<string[]>([]);

  useEffect(() => {
    api.readyQuestions(locale).then(setReady, () => {}); // asking says so if the service is down
  }, [locale]);

  const ask = (asked: string) =>
    void action.run(async () => {
      const reply = await api.ask(asked, locale);
      setTurns((before) => [...before, { question: asked, reply }]);
      setQuestion("");
    });

  return (
    <>
      <Scene instrument>
        <div className="page scene-title">
          <h1>{t("features.companion.name")}</h1>
          <p className="mt-3 max-w-[40ch] text-xl">{t("companion.intro")}</p>
        </div>
      </Scene>
      <div className="page flex max-w-[52rem] flex-col gap-12 pt-8">
        {turns.length > 0 && (
          <ol className="flex flex-col gap-12">
            {turns.map((turn, i) => (
              <li key={i}>
                <Answer {...turn} last={i === turns.length - 1} busy={action.busy} ask={ask} />
              </li>
            ))}
          </ol>
        )}
        <form
          className="flex flex-col gap-4"
          onSubmit={(e) => {
            e.preventDefault();
            ask(question);
          }}
        >
          <Field
            label={t("companion.question")} hint={t("companion.private")} name="question" enterKeyHint="send" autoComplete="off"
            maxLength={300} required value={question} onChange={(e) => setQuestion(e.target.value)}
          />
          <Problem action={action} />
          <div>
            <button className="button" disabled={action.busy}>
              {action.busy ? t("form.working") : t("companion.ask")}
            </button>
          </div>
        </form>
        {turns.length === 0 && ready.length > 0 && (
          <section>
            <h2 className="text-2xl">{t("companion.suggest")}</h2>
            <Questions questions={ready} busy={action.busy} ask={ask} />
          </section>
        )}
        <section className="notice">
          <h2 className="text-2xl">{t("companion.noticeTitle")}</h2>
          <p className="mt-2">{t("companion.notice")}</p>
        </section>
      </div>
    </>
  );
}

function Questions({ questions, busy, ask }: { questions: string[]; busy: boolean; ask: (question: string) => void }) {
  return (
    <ul className="mt-4 flex flex-col items-start gap-2">
      {questions.map((question) => (
        <li key={question}>
          <button type="button" className="link text-left disabled:text-soft" disabled={busy} onClick={() => ask(question)}>
            {question}
          </button>
        </li>
      ))}
    </ul>
  );
}

function Answer({ question, reply, last, busy, ask }: Turn & { last: boolean; busy: boolean; ask: (question: string) => void }) {
  const t = useTranslations("companion");
  const heading = useRef<HTMLHeadingElement>(null);
  const { kind, title, text, sources, open_page, reading, passages, all_words, related } = reply;
  const written = kind === "passages" ? t("passages") : kind === "nothing" ? t("nothing") : text;

  useEffect(() => heading.current?.focus(), []);

  return (
    <article data-reply={kind}>
      <p className="ml-auto w-fit max-w-[34ch] rounded-3xl rounded-br-md bg-raised px-5 pt-3 pb-2 text-lg break-words">
        <span className="sr-only">{t("you")} </span>
        {question}
      </p>
      <h2 ref={heading} tabIndex={-1} className="mt-6 text-2xl">
        {title ?? t("reply")}
      </h2>
      <p className={`mt-3 text-lg whitespace-pre-line ${kind === "help" ? "note" : ""}`}>{written}</p>
      {reading && <OwnChart about={reading} />}
      {open_page && (
        <Link href={`/features/${open_page}`} className="button button-quiet mt-5">
          {t(`open.${open_page}`)}
        </Link>
      )}
      {sources.length > 0 && (
        <section className="mt-7">
          <h3 className="text-lg font-bold">{t("sources")}</h3>
          <p className="mt-1 text-sm text-soft">{t("unreviewed")}</p>
          <ul className="mt-4 flex flex-col gap-5">
            {sources.map((source) => (
              <li key={source.page_url + source.text}>
                {source.text ? <q lang="en">{source.text}</q> : <span>{t("table")}</span>}
                <Citation book={source.book} page={source.page} url={source.page_url} />
              </li>
            ))}
          </ul>
        </section>
      )}
      {passages.length > 0 && (
        <>
          {!all_words && <p className="note mt-4 w-fit">{t("some")}</p>}
          <ol className="mt-6 divide-y divide-line border-y border-line">
            {passages.map((passage, i) => (
              <li key={i} className="py-6">
                <Passage passage={passage} />
              </li>
            ))}
          </ol>
        </>
      )}
      {last && related.length > 0 && (
        <section className="mt-7">
          <h3 className="text-lg font-bold">{t("related")}</h3>
          <Questions questions={related} busy={busy} ask={ask} />
        </section>
      )}
    </article>
  );
}

const ABOUT: Record<NonNullable<Reply["reading"]>, { areas?: Area[]; trades?: boolean }> = {
  all: {},
  marriage: { areas: ["marriage", "family"] },
  work: { areas: ["work", "money", "name", "learning"], trades: true },
};

/** The books on one's own chart. The birth details stay in this answer and go with it. */
function OwnChart({ about }: { about: NonNullable<Reply["reading"]> }) {
  const t = useTranslations("readings");
  const action = useAction();
  const [birth, setBirth] = useState<Birth | null>(null);
  if (birth)
    return (
      <div className="mt-7 flex flex-col gap-5">
        <Readings birth={birth} title={t("companion.title")} intro={t("companion.intro")} level={3} {...ABOUT[about]} />
        <button type="button" className="link w-fit" onClick={() => setBirth(null)}>
          {t("companion.change")}
        </button>
      </div>
    );
  return (
    <details className="notice mt-6">
      <summary className="font-bold text-haldi">{t("companion.open")}</summary>
      <p className="mt-3 mb-5">{t("companion.private")}</p>
      <BirthForm action={action} onSubmit={async (entered) => setBirth(entered.birth)} onPhase={() => {}} submitLabel={t("companion.submit")} />
    </details>
  );
}
