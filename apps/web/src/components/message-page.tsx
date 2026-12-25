import { useTranslations } from "next-intl";
import { Link } from "@/i18n/navigation";
import { NarrowPage } from "./narrow-page";

export function MessagePage({ message }: { message: "deleted" | "notFound" }) {
  const t = useTranslations(message);
  return (
    <NarrowPage title={t("title")}>
      <p>{t("body")}</p>
      <p>
        <Link href="/" className="link">
          {t("home")}
        </Link>
      </p>
    </NarrowPage>
  );
}
