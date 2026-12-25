import { useTranslations } from "next-intl";
import { Link } from "@/i18n/navigation";

export function Footer() {
  const t = useTranslations("nav");
  return (
    <footer className="mt-24 border-t border-line">
      <nav aria-label={t("legal")} className="page flex flex-wrap gap-x-6 gap-y-2 py-6">
        <Link href="/privacy" className="link">
          {t("privacy")}
        </Link>
        <Link href="/terms" className="link">
          {t("terms")}
        </Link>
      </nav>
    </footer>
  );
}
