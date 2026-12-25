"use client";

import { useLocale, useTranslations } from "next-intl";
import { useState } from "react";
import { Field, Form, text } from "@/components/form";
import { NarrowPage } from "@/components/narrow-page";
import { confirmUrl } from "@/lib/confirm-url";
import { supabase } from "@/lib/supabase";
import { must, useAction } from "@/lib/use-action";

export function Forgot() {
  const t = useTranslations();
  const locale = useLocale();
  const action = useAction();
  const [sentTo, setSentTo] = useState<string | null>(null);
  if (sentTo)
    return (
      <NarrowPage title={t("forgot.sentTitle")}>
        <p>{t("forgot.sentBody", { email: sentTo })}</p>
      </NarrowPage>
    );
  return (
    <NarrowPage title={t("forgot.title")}>
      <p>{t("forgot.body")}</p>
      <Form
        action={action}
        submit={t("forgot.submit")}
        onSubmit={async (data) => {
          const email = text(data, "email").trim();
          await must(supabase.auth.resetPasswordForEmail(email, { redirectTo: confirmUrl(locale) }));
          setSentTo(email);
        }}
      >
        <Field label={t("form.email")} name="email" type="email" autoComplete="email" required />
      </Form>
    </NarrowPage>
  );
}
