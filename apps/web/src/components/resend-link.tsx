"use client";

import { useLocale, useTranslations } from "next-intl";
import { useState } from "react";
import { confirmUrl } from "@/lib/confirm-url";
import { supabase } from "@/lib/supabase";
import { must, useAction } from "@/lib/use-action";
import { Done, Form } from "./form";

export function ResendLink({ email }: { email: string }) {
  const t = useTranslations("signUp");
  const locale = useLocale();
  const action = useAction();
  const [sent, setSent] = useState(false);
  return (
    <>
      <Form
        quiet
        action={action}
        submit={t("resend")}
        onSubmit={async () => {
          setSent(false);
          await must(
            supabase.auth.resend({ type: "signup", email, options: { emailRedirectTo: confirmUrl(locale) } }),
          );
          setSent(true);
        }}
      />
      <Done>{sent && t("resent")}</Done>
    </>
  );
}
