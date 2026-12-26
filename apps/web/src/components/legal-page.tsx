import { useMessages, useTranslations } from "next-intl";
import { TEST_SITE } from "@/lib/site";
import { NarrowPage } from "./narrow-page";

// Keep equal to NOTICE_VERSION in apps/api/medhodya/services/account.py. A test compares them.
const NOTICE_VERSION = "2026-12-draft-4";

/** What only concerns people with an account. */
const ABOUT_ACCOUNTS = ["rights", "adults", "end"];

export function LegalPage({ document }: { document: "privacy" | "terms" }) {
  const t = useTranslations("legal");
  const { [document]: whole, noAccounts } = useMessages().legal;
  const sections = Object.entries(TEST_SITE ? { ...whole, ...noAccounts[document] } : whole).filter(
    ([key]) => !(TEST_SITE && ABOUT_ACCOUNTS.includes(key)),
  );
  return (
    <NarrowPage title={t(document === "privacy" ? "privacyTitle" : "termsTitle")}>
      <p className="note">{t("draft", { version: NOTICE_VERSION })}</p>
      {sections.map(([key, section]) => (
        <section key={key}>
          <h2>{section.title}</h2>
          <p className="mt-1">{section.body}</p>
        </section>
      ))}
    </NarrowPage>
  );
}
