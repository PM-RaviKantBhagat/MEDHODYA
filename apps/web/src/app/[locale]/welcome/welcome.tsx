"use client";

import { useLocale, useTranslations } from "next-intl";
import { Form } from "@/components/form";
import { NarrowPage } from "@/components/narrow-page";
import { SignedIn } from "@/components/signed-in";
import { Link, useRouter } from "@/i18n/navigation";
import { api } from "@/lib/api";
import { useAction } from "@/lib/use-action";

export function Welcome() {
  const t = useTranslations("welcome");
  const locale = useLocale();
  const router = useRouter();
  const action = useAction();
  return (
    <NarrowPage title={t("title")}>
      <SignedIn>
        {({ consents }) => (
          <>
            <p>{t("body")}</p>
            <Form
              action={action}
              submit={t("submit")}
              onSubmit={async () => {
                await api.agree(["adult_declaration", "terms"], consents.notice_version, locale);
                router.replace("/settings");
              }}
            >
              <label className="flex items-start gap-3">
                <input type="checkbox" className="check" required />
                <span>{t("adult")}</span>
              </label>
              <label className="flex items-start gap-3">
                <input type="checkbox" className="check" required />
                <span>
                  {t.rich("terms", {
                    terms: (chunks) => (
                      <Link href="/terms" target="_blank" className="link">
                        {chunks}
                      </Link>
                    ),
                    privacy: (chunks) => (
                      <Link href="/privacy" target="_blank" className="link">
                        {chunks}
                      </Link>
                    ),
                  })}
                </span>
              </label>
            </Form>
            <p>
              {t.rich("decline", {
                settings: (chunks) => (
                  <Link href="/settings" className="link">
                    {chunks}
                  </Link>
                ),
              })}
            </p>
          </>
        )}
      </SignedIn>
    </NarrowPage>
  );
}
