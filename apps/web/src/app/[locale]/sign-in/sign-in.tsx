"use client";

import { useTranslations } from "next-intl";
import { useState } from "react";
import { Field, Form, PasswordField, text } from "@/components/form";
import { NarrowPage } from "@/components/narrow-page";
import { ResendLink } from "@/components/resend-link";
import { Link } from "@/i18n/navigation";
import { useContinue } from "@/lib/session";
import { supabase } from "@/lib/supabase";
import { must, useAction } from "@/lib/use-action";

export function SignIn() {
  const t = useTranslations();
  const action = useAction();
  const goOn = useContinue();
  const [email, setEmail] = useState("");
  return (
    <NarrowPage title={t("signIn.title")}>
      <Form
        action={action}
        submit={t("signIn.submit")}
        onSubmit={async (data) => {
          await must(supabase.auth.signInWithPassword({ email: email.trim(), password: text(data, "password") }));
          await goOn();
        }}
      >
        <Field
          label={t("form.email")}
          name="email"
          type="email"
          autoComplete="email"
          required
          value={email}
          onChange={(e) => setEmail(e.target.value)}
        />
        <PasswordField label={t("form.password")} />
      </Form>
      {action.error === "email_not_confirmed" && <ResendLink email={email.trim()} />}
      <p>
        <Link href="/forgot-password" className="link">
          {t("signIn.forgot")}
        </Link>
      </p>
      <p>
        {t("signIn.noAccount")}{" "}
        <Link href="/sign-up" className="link">
          {t("nav.signUp")}
        </Link>
      </p>
    </NarrowPage>
  );
}
