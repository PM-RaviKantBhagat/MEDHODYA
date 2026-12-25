"use client";

import { useTranslations } from "next-intl";
import { useState } from "react";
import { Done, Form, PasswordField, text } from "@/components/form";
import { NarrowPage } from "@/components/narrow-page";
import { Link } from "@/i18n/navigation";
import { useSession } from "@/lib/session";
import { supabase } from "@/lib/supabase";
import { must, useAction } from "@/lib/use-action";

export function Reset() {
  const t = useTranslations();
  const { status } = useSession();
  const action = useAction();
  const [done, setDone] = useState(false);
  return (
    <NarrowPage title={t("reset.title")}>
      {status === "loading" && <p>{t("form.loading")}</p>}
      {status === "signedOut" && (
        <>
          <p>{t("reset.noSession")}</p>
          <p>
            <Link href="/forgot-password" className="link">
              {t("reset.again")}
            </Link>
          </p>
        </>
      )}
      {status === "signedIn" && !done && (
        <Form
          action={action}
          submit={t("reset.submit")}
          onSubmit={async (data) => {
            await must(supabase.auth.updateUser({ password: text(data, "password") }));
            await must(supabase.auth.signOut({ scope: "others" }));
            setDone(true);
          }}
        >
          <PasswordField label={t("form.newPassword")} isNew />
        </Form>
      )}
      <Done>{done && t("reset.done")}</Done>
      {done && (
        <p>
          <Link href="/settings" className="link">
            {t("nav.settings")}
          </Link>
        </p>
      )}
    </NarrowPage>
  );
}
