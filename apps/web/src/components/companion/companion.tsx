"use client";

import { useLocale, useTranslations } from "next-intl";
import { useEffect, useRef, useState } from "react";
import { Problem } from "@/components/form";
import type { Locale } from "@/i18n/routing";
import { api, type Stage, type Topic, type Turn } from "@/lib/api";
import { device, useDevice, type Chat } from "@/lib/device";
import { useAction } from "@/lib/use-action";
import { Answer, Asked, Paragraphs } from "./answer";
import { ConnectDialog, useBirthLine } from "./connect-chart";
import { Sidebar } from "./sidebar";

/** The big questions a person comes with. The last one opens a list of ready questions instead. */
const CARDS = [
  { key: "chart", topic: "chart" },
  { key: "dasha", topic: "dasha" },
  { key: "career", topic: "career" },
  { key: "navamsha", topic: "navamsha" },
] as const;

type Draft = { question: string; stage: Stage | null; paragraphs: Turn["paragraphs"] };
type Waiting = { question: string; topic: Topic | null; message: string };

export function CompanionChat() {
  const t = useTranslations("companion");
  const locale = useLocale() as Locale;
  const { chats, open, profile, ai } = useDevice();
  const chat = chats.find((c) => c.id === open) ?? null;
  const action = useAction();
  const [question, setQuestion] = useState("");
  const [draft, setDraft] = useState<Draft | null>(null);
  const [ready, setReady] = useState<string[]>([]);
  const [listed, setListed] = useState(false);
  const [canUseAi, setCanUseAi] = useState(false);
  /** The question that is answered once a chart is connected. */
  const [connecting, setConnecting] = useState<Waiting | "chart" | null>(null);
  const [panel, setPanel] = useState(false);
  const input = useRef<HTMLTextAreaElement>(null);
  const end = useRef<HTMLDivElement>(null);
  const birthLine = useBirthLine();

  useEffect(() => {
    api.readyQuestions(locale).then(setReady, () => {}); // asking says so if the service is down
    api.abilities().then((a) => setCanUseAi(a.ai), () => {});
  }, [locale]);

  const ask = (asked: string, topic: Topic | null = null, options: { birth?: typeof profile; ai?: boolean; instead?: string } = {}) =>
    void action.run(async () => {
      const birth = (options.birth ?? profile)?.birth ?? null;
      setDraft({ question: asked, stage: null, paragraphs: [] });
      requestAnimationFrame(() => end.current?.scrollIntoView({ block: "end" }));
      try {
        const turn = await api.chat(
          {
            question: asked,
            language: locale,
            before: (chat?.messages ?? []).filter((m) => m.id !== options.instead).slice(-4).map(({ question, turn: { kind, topic, years } }) => ({ question, kind, topic, years })),
            birth,
            topic,
            use_ai: canUseAi && (options.ai ?? ai),
          },
          (stage) => setDraft((d) => d && { ...d, stage }),
          (p) => setDraft((d) => d && { ...d, paragraphs: [...d.paragraphs, p] }),
        );
        device.add(chat?.id ?? null, asked, turn, options.instead);
        setQuestion("");
      } catch (problem) {
        setQuestion(asked); // nothing typed is lost
        throw problem;
      } finally {
        setDraft(null);
      }
      input.current?.focus({ preventScroll: true });
    });

  const messages = chat?.messages ?? [];
  return (
    <div className="page grid gap-x-10 pt-4 pb-6 lg:grid-cols-[17rem_minmax(0,1fr)]">
      <button type="button" className="button button-quiet mb-4 w-fit lg:hidden" aria-expanded={panel} aria-controls="companion-panel" onClick={() => setPanel(!panel)}>
        {t(panel ? "hidePanel" : "showPanel")}
      </button>
      <aside id="companion-panel" className={`${panel ? "mb-8" : "max-lg:hidden"} lg:sticky lg:top-4 lg:max-h-[calc(100dvh-2rem)] lg:self-start lg:overflow-y-auto`} aria-label={t("panel")}>
        <Sidebar canUseAi={canUseAi} onConnect={() => setConnecting("chart")} onOpen={() => setPanel(false)} busy={action.busy} />
      </aside>

      <section className="flex min-h-[calc(100dvh-9rem)] min-w-0 flex-col" aria-label={t("conversation")}>
        <h1 className={messages.length > 0 || draft ? "sr-only" : "text-[clamp(1.9rem,1.5rem+1.8vw,2.9rem)]"}>{t("title")}</h1>
        {messages.length === 0 && !draft && (
          <Welcome
            busy={action.busy}
            onCard={(key, topic) => ask(t(`cards.${key}`), topic)}
            onGeneral={() => {
              setListed(true);
              input.current?.focus({ preventScroll: true });
            }}
          />
        )}
        {listed && messages.length === 0 && !draft && ready.length > 0 && (
          <section className="mt-8">
            <h2 className="text-xl">{t("suggest")}</h2>
            <ul className="mt-2 flex flex-col items-start gap-1.5">
              {ready.map((q) => (
                <li key={q}>
                  <button type="button" className="link text-left" disabled={action.busy} onClick={() => ask(q)}>
                    {q}
                  </button>
                </li>
              ))}
            </ul>
          </section>
        )}

        <ol className="flex flex-col gap-12">
          {messages.map((message, i) => (
            <li key={message.id}>
              <Answer
                message={message} last={i === messages.length - 1} busy={action.busy} connected={profile !== null} offerAi={canUseAi && !ai}
                ask={ask}
                onConnect={() => setConnecting({ question: message.question, topic: message.turn.topic, message: message.id })}
                onAllowAi={() => {
                  device.allowAi(true);
                  ask(message.question, null, { ai: true, instead: message.id });
                }}
                onRate={(helpful) => chat && device.rate(chat.id, message.id, helpful)}
              />
            </li>
          ))}
          {draft && (
            <li>
              <Asked question={draft.question} />
              <Paragraphs paragraphs={draft.paragraphs} />
            </li>
          )}
        </ol>
        <p role="status" className={draft ? "mt-5 flex items-center gap-3 text-soft" : "sr-only"}>
          {draft ? (
            <>
              <span className="thinking" aria-hidden="true" />
              {t(`stages.${draft.stage ?? "sent"}`)}
            </>
          ) : messages.length > 0 ? (
            t("done")
          ) : null}
        </p>
        <div ref={end} className="h-10 scroll-mb-28" aria-hidden="true" />

        <form
          className="composer"
          onSubmit={(e) => {
            e.preventDefault();
            if (question.trim()) ask(question.trim());
          }}
        >
          <Problem action={action} />
          <div className="flex items-end gap-2">
            <label htmlFor="companion-question" className="sr-only">
              {t("question")}
            </label>
            <textarea
              id="companion-question" ref={input} className="field resize-none" rows={question.length > 60 ? 3 : 1} maxLength={300} required enterKeyHint="send"
              placeholder={t("placeholder")} aria-describedby="companion-private" value={question} onChange={(e) => setQuestion(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
                  e.preventDefault();
                  e.currentTarget.form?.requestSubmit();
                }
              }}
            />
            <button className="button shrink-0" disabled={action.busy}>
              {t(action.busy ? "sending" : "ask")}
            </button>
          </div>
          <div className="mt-2 flex flex-wrap items-baseline gap-x-4 gap-y-1 text-sm">
            <button type="button" className="link" onClick={() => (profile ? setPanel(true) : setConnecting("chart"))} data-connected={profile !== null}>
              {profile ? t("chart.connected", { birth: birthLine(profile) }) : t("chart.none")}
            </button>
            <p id="companion-private" className="text-soft">
              {t("private")}
            </p>
          </div>
        </form>
      </section>

      <ConnectDialog
        open={connecting !== null}
        onClose={() => setConnecting(null)}
        onDone={(entered) => {
          const next = connecting;
          setConnecting(null);
          if (next && next !== "chart") ask(next.question, next.topic, { birth: entered, instead: next.message });
          else input.current?.focus({ preventScroll: true });
        }}
      />
    </div>
  );
}

function Welcome({ busy, onCard, onGeneral }: { busy: boolean; onCard: (key: (typeof CARDS)[number]["key"], topic: Topic) => void; onGeneral: () => void }) {
  const t = useTranslations("companion");
  return (
    <>
      <p className="mt-4 max-w-[56ch] text-xl">{t("welcome")}</p>
      <ul className="mt-8 grid gap-3 sm:grid-cols-2">
        {CARDS.map(({ key, topic }) => (
          <li key={key}>
            <button type="button" className="prompt-card" disabled={busy} onClick={() => onCard(key, topic)}>
              <span className="text-lg font-bold">{t(`cards.${key}`)}</span>
              <span className="text-sm text-soft">{t(`cardNotes.${key}`)}</span>
            </button>
          </li>
        ))}
        <li className="sm:col-span-2">
          <button type="button" className="prompt-card" disabled={busy} onClick={onGeneral}>
            <span className="text-lg font-bold">{t("cards.general")}</span>
            <span className="text-sm text-soft">{t("cardNotes.general")}</span>
          </button>
        </li>
      </ul>
    </>
  );
}

/** A conversation as a file the person can keep. */
export function asText(chat: Chat, t: (key: "you" | "reply" | "exportNote" | "chartAnswer") => string): string {
  const said = ({ turn }: Chat["messages"][number]) =>
    [
      turn.title,
      turn.text,
      ...turn.paragraphs.map((p) => `${p.text} ${p.cites.map((n) => `[${n}]`).join("")}`),
      turn.report && t("chartAnswer"),
      ...turn.passages.map((p) => `> ${p.parts.map((x) => x.text).join("").replaceAll("\n", " ")}\n> ${p.book.title}, ${p.page_url}`),
      ...turn.sources.map((s, i) => `[${i + 1}] ${s.book.title}, ${s.book.author}${s.page ? `, ${s.page}` : ""}: ${s.page_url}`),
    ]
      .filter(Boolean)
      .join("\n\n");
  return [`# ${chat.title}`, t("exportNote"), ...chat.messages.map((m) => `## ${t("you")} ${m.question}\n\n${said(m)}`)].join("\n\n");
}
