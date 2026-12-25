"use client";

import { useLocale, useTranslations } from "next-intl";
import { useState } from "react";
import { Field, Form, PasswordField, text } from "@/components/form";
import { NarrowPage } from "@/components/narrow-page";
import { ResendLink } from "@/components/resend-link";
import { Link } from "@/i18n/navigation";
import { confirmUrl } from "@/lib/confirm-url";
import { supabase } from "@/lib/supabase";
import { must, useAction } from "@/lib/use-action";

export function SignUp() {
  const t = useTranslations();
  const locale = useLocale();
  const action = useAction();
  const [sentTo, setSentTo] = useState<string | null>(null);

  if (sentTo)
    return (
      <NarrowPage title={t("signUp.sentTitle")}>
        <p>{t("signUp.sentBody", { email: sentTo })}</p>
        <ResendLink email={sentTo} />
      </NarrowPage>
    );

  return (
    <NarrowPage title={t("signUp.title")}>
      <p>{t("signUp.adults")}</p>
      <Form
        action={action}
        submit={t("signUp.submit")}
        onSubmit={async (data) => {
          const email = text(data, "email").trim();
          await must(
            supabase.auth.signUp({
              email,
              password: text(data, "password"),
              options: { data: { language: locale }, emailRedirectTo: confirmUrl(locale) },
            }),
          );
          setSentTo(email);
        }}
      >
        <Field label={t("form.email")} name="email" type="email" autoComplete="email" required />
        <PasswordField label={t("form.password")} isNew />
      </Form>
      <p>
        {t("signUp.haveAccount")}{" "}
        <Link href="/sign-in" className="link">
          {t("nav.signIn")}
        </Link>
      </p>
    </NarrowPage>
  );
}
