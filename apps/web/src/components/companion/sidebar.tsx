"use client";

import { useTranslations } from "next-intl";
import { useState } from "react";
import { Link } from "@/i18n/navigation";
import { device, useDevice, type Chat } from "@/lib/device";
import { asText } from "./companion";
import { useBirthLine } from "./connect-chart";

export function Sidebar({ canUseAi, onConnect, onOpen, busy }: { canUseAi: boolean; onConnect: () => void; onOpen: () => void; busy: boolean }) {
  const t = useTranslations("companion");
  const { chats, open, profile, keepChats, keepProfile, ai } = useDevice();
  const birthLine = useBirthLine();
  const current = chats.find((c) => c.id === open);
  const topic = current?.messages.findLast((m) => m.turn.topic)?.turn.topic;
  return (
    <div className="flex flex-col gap-7 pr-1">
      <button
        type="button" className="button w-full" disabled={busy}
        onClick={() => {
          device.start();
          onOpen();
        }}
      >
        {t("new")}
      </button>

      <nav aria-label={t("history")}>
        <h2 className="text-lg">{t("history")}</h2>
        {chats.length === 0 ? (
          <p className="mt-1 text-sm text-soft">{t("noChats")}</p>
        ) : (
          <ul className="mt-2 flex flex-col gap-1">
            {chats.map((chat) => (
              <ChatRow key={chat.id} chat={chat} current={chat.id === open} busy={busy} onOpen={onOpen} />
            ))}
          </ul>
        )}
        <label className="mt-3 flex items-start gap-3 text-sm">
          <input type="checkbox" className="check" checked={keepChats} onChange={(e) => device.keepChats(e.target.checked)} />
          <span>{t("keepChats")}</span>
        </label>
        {chats.length > 0 && <TwoStep className="mt-3" label={t("removeAll")} sure={t("sureAll")} disabled={busy} onYes={device.removeAll} />}
      </nav>

      <section>
        <h2 className="text-lg">{t("memory.title")}</h2>
        {profile ? (
          <dl className="mt-2 flex flex-col gap-2 text-sm [&_dt]:text-soft">
            <div>
              <dt>{t("memory.told")}</dt>
              <dd>{birthLine(profile)}</dd>
              <dd className="text-soft">{t(keepProfile ? "memory.kept" : "memory.visit")}</dd>
            </div>
            {topic && (
              <div>
                <dt>{t("memory.guessed")}</dt>
                <dd>{t(`topics.${topic}`)}</dd>
              </div>
            )}
            <button type="button" className="link w-fit" onClick={device.disconnect}>
              {t("chart.disconnect")}
            </button>
          </dl>
        ) : (
          <>
            <p className="mt-1 text-sm text-soft">{t("memory.nothing")}</p>
            <button type="button" className="link mt-2 text-sm" onClick={onConnect}>
              {t("chart.title")}
            </button>
          </>
        )}
        <Link href="/features/reports" className="link mt-3 block w-fit text-sm">
          {t("openReports")}
        </Link>
      </section>

      <section>
        <h2 className="text-lg">{t("ai.title")}</h2>
        {canUseAi ? (
          <label className="mt-2 flex items-start gap-3 text-sm">
            <input type="checkbox" className="check" checked={ai} onChange={(e) => device.allowAi(e.target.checked)} />
            <span>{t("ai.allow")}</span>
          </label>
        ) : (
          <p className="mt-1 text-sm text-soft">{t("ai.off")}</p>
        )}
      </section>
      <p className="text-sm text-soft">{t("notice")}</p>
    </div>
  );
}

function ChatRow({ chat, current, busy, onOpen }: { chat: Chat; current: boolean; busy: boolean; onOpen: () => void }) {
  const t = useTranslations("companion");
  const [name, setName] = useState<string | null>(null);

  function save() {
    if (name?.trim()) device.rename(chat.id, name.trim());
    setName(null);
  }
  function download() {
    const url = URL.createObjectURL(new Blob([asText(chat, t)], { type: "text/markdown;charset=utf-8" }));
    const link = Object.assign(document.createElement("a"), { href: url, download: "medhodya-chat.md" });
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  return (
    <li className={`rounded-xl ${current ? "bg-raised" : ""}`} data-chat>
      {name === null ? (
        <button
          type="button" disabled={busy} aria-current={current || undefined} className="block w-full truncate rounded-xl px-3 pt-2.5 pb-1.5 text-left hover:bg-raised"
          onClick={() => {
            device.openChat(chat.id);
            onOpen();
          }}
        >
          {chat.title}
        </button>
      ) : (
        <form
          className="flex flex-col gap-2 p-2"
          onSubmit={(e) => {
            e.preventDefault();
            save();
          }}
        >
          <input className="field" aria-label={t("newName")} value={name} maxLength={80} autoFocus onChange={(e) => setName(e.target.value)} onKeyDown={(e) => e.key === "Escape" && setName(null)} />
          <button className="link w-fit text-sm">{t("saveName")}</button>
        </form>
      )}
      {current && name === null && (
        <div className="flex flex-wrap gap-x-4 gap-y-1 px-3 pb-2.5 text-sm">
          <button type="button" className="link" onClick={() => setName(chat.title)}>
            {t("rename")}
          </button>
          <button type="button" className="link" onClick={download}>
            {t("export")}
          </button>
          <button type="button" className="link" disabled={busy} onClick={() => device.clear(chat.id)}>
            {t("clear")}
          </button>
          <TwoStep label={t("remove")} sure={t("sure")} disabled={busy} onYes={() => device.remove(chat.id)} />
        </div>
      )}
    </li>
  );
}

/** Deleting cannot be undone, so the button asks once more in its own place. */
function TwoStep({ label, sure, onYes, disabled, className = "" }: { label: string; sure: string; onYes: () => void; disabled: boolean; className?: string }) {
  const [asked, setAsked] = useState(false);
  return (
    <button
      type="button" disabled={disabled} className={`link text-sm ${asked ? "font-bold text-rose" : ""} ${className}`} onBlur={() => setAsked(false)}
      onClick={() => {
        if (asked) onYes();
        setAsked(!asked);
      }}
    >
      {asked ? sure : label}
    </button>
  );
}
