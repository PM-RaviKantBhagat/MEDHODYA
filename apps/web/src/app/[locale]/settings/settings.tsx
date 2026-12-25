"use client";

import { useFormatter, useTranslations } from "next-intl";
import { useId, useState, type ReactNode } from "react";
import { Done, Field, Form, PasswordField, text } from "@/components/form";
import { NarrowPage } from "@/components/narrow-page";
import { SignedIn } from "@/components/signed-in";
import { Link, useRouter } from "@/i18n/navigation";
import { routing, type Locale } from "@/i18n/routing";
import { api, type Consents, type Me } from "@/lib/api";
import { supabase } from "@/lib/supabase";
import { must, useAction } from "@/lib/use-action";

export function Settings() {
  const t = useTranslations("settings");
  return (
    <NarrowPage title={t("title")}>
      <SignedIn>
        {({ me, consents, setMe }) => (
          <div className="flex flex-col gap-12">
            {me.email && <p>{t("signedInAs", { email: me.email })}</p>}
            <Section title={t("profileTitle")}>
              <Profile me={me} setMe={setMe} />
            </Section>
            <Section title={t("consentsTitle")}>
              <ConsentRecord consents={consents} />
            </Section>
            <Section title={t("exportTitle")}>
              <Export />
            </Section>
            <Section title={t("deleteTitle")}>
              <Delete email={me.email} />
            </Section>
          </div>
        )}
      </SignedIn>
    </NarrowPage>
  );
}

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="flex flex-col gap-4 border-t-2 border-ink pt-5">
      <h2>{title}</h2>
      {children}
    </section>
  );
}

function Profile({ me, setMe }: { me: Me; setMe: (me: Me) => void }) {
  const t = useTranslations();
  const router = useRouter();
  const action = useAction();
  const languageId = useId();
  const [saved, setSaved] = useState(false);
  return (
    <>
      <Form
        action={action}
        submit={t("settings.save")}
        onSubmit={async (data) => {
          setSaved(false);
          const language = text(data, "language") as Locale;
          setMe(await api.updateMe({ display_name: text(data, "name"), preferred_language: language }));
          setSaved(true);
          router.replace("/settings", { locale: language });
        }}
      >
        <Field
          label={t("settings.displayName")}
          name="name"
          autoComplete="name"
          maxLength={80}
          defaultValue={me.display_name ?? ""}
        />
        <div>
          <label htmlFor={languageId} className="mb-1 block font-semibold">
            {t("settings.language")}
          </label>
          <select id={languageId} name="language" className="field" defaultValue={me.preferred_language}>
            {routing.locales.map((l) => (
              <option key={l} value={l} lang={l}>
                {t(`languages.${l}`)}
              </option>
            ))}
          </select>
        </div>
      </Form>
      <Done>{saved && t("settings.saved")}</Done>
    </>
  );
}

function ConsentRecord({ consents }: { consents: Consents }) {
  const t = useTranslations();
  const format = useFormatter();
  return (
    <>
      {consents.history.length === 0 && <p>{t("settings.consentsNone")}</p>}
      <ul className="flex flex-col gap-1">
        {consents.history.map((c) => (
          <li key={`${c.purpose}${c.created_at}`}>
            {t(c.granted ? "settings.consentRow" : "settings.consentRowWithdrawn", {
              purpose: t(`purposes.${c.purpose}`),
              date: format.dateTime(new Date(c.created_at), { dateStyle: "long", timeStyle: "short" }),
            })}
          </li>
        ))}
      </ul>
      {consents.needed.length > 0 && (
        <p>
          <Link href="/welcome" className="link">
            {t("settings.consentsGive")}
          </Link>
        </p>
      )}
      <p className="text-ink-soft">{t("settings.consentsNote")}</p>
    </>
  );
}

function Export() {
  const t = useTranslations("settings");
  const action = useAction();
  const [done, setDone] = useState(false);
  return (
    <>
      <p>{t("exportBody")}</p>
      <Form
        quiet
        action={action}
        submit={t("export")}
        onSubmit={async () => {
          setDone(false);
          const url = URL.createObjectURL(await api.export());
          const link = document.createElement("a");
          link.href = url;
          link.download = `medhodya-${new Date().toISOString().slice(0, 10)}.json`;
          link.click();
          setTimeout(() => URL.revokeObjectURL(url), 10_000);
          setDone(true);
        }}
      />
      <Done>{done && t("exported")}</Done>
    </>
  );
}

function Delete({ email }: { email: string | null }) {
  const t = useTranslations("settings");
  const router = useRouter();
  const action = useAction();
  return (
    <>
      <p>{t("deleteBody")}</p>
      <Form
        action={action}
        submit={t("delete")}
        onSubmit={async (data) => {
          // The API deletes only after a fresh sign-in, so a borrowed open browser is not enough.
          await must(supabase.auth.signInWithPassword({ email: email ?? "", password: text(data, "password") }));
          await api.deleteMe();
          router.replace("/account-deleted");
          await supabase.auth.signOut({ scope: "local" });
        }}
      >
        <PasswordField label={t("deletePassword")} />
      </Form>
    </>
  );
}
