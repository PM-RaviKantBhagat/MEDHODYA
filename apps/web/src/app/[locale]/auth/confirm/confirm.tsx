"use client";

import { useTranslations } from "next-intl";
import { Form } from "@/components/form";
import { NarrowPage } from "@/components/narrow-page";
import { useRouter } from "@/i18n/navigation";
import { useContinue } from "@/lib/session";
import { supabase } from "@/lib/supabase";
import { must, useAction } from "@/lib/use-action";

/** The link works only after a button press, because mail scanners open links and would use them up. */
export function Confirm({ tokenHash, type }: { tokenHash: string | null; type: "email" | "recovery" | null }) {
  const t = useTranslations("confirm");
  const router = useRouter();
  const goOn = useContinue();
  const action = useAction();
  if (!tokenHash || !type)
    return (
      <NarrowPage title={t("emailTitle")}>
        <p>{t("badLink")}</p>
      </NarrowPage>
    );
  return (
    <NarrowPage title={t(`${type}Title`)}>
      <p>{t(`${type}Body`)}</p>
      <Form
        action={action}
        submit={t(`${type}Submit`)}
        onSubmit={async () => {
          await must(supabase.auth.verifyOtp({ token_hash: tokenHash, type }));
          if (type === "recovery") router.replace("/reset-password");
          else await goOn();
        }}
      />
    </NarrowPage>
  );
}
