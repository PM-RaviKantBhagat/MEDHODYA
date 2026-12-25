import { useMessages, useTranslations } from "next-intl";
import { NarrowPage } from "./narrow-page";

// Keep equal to NOTICE_VERSION in apps/api/medhodya/services/account.py. A test compares them.
const NOTICE_VERSION = "2026-12-draft-1";

export function LegalPage({ document }: { document: "privacy" | "terms" }) {
  const t = useTranslations("legal");
  const sections = Object.entries(useMessages().legal[document]);
  return (
    <NarrowPage title={t(document === "privacy" ? "privacyTitle" : "termsTitle")}>
      <p className="border-l-4 border-rani bg-haldi-pale px-4 py-2">{t("draft", { version: NOTICE_VERSION })}</p>
      {sections.map(([key, section]) => (
        <section key={key}>
          <h2>{section.title}</h2>
          <p className="mt-1">{section.body}</p>
        </section>
      ))}
    </NarrowPage>
  );
}
