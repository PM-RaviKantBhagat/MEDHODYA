import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { Reports } from "@/components/reports/reports";
import type { Locale } from "@/i18n/routing";

type Props = PageProps<"/[locale]/features/reports">;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const t = await getTranslations({ locale: (await params).locale as Locale });
  return { title: t("features.reports.name"), description: t("features.reports.about") };
}

export default async function ReportsPage({ params }: Props) {
  setRequestLocale((await params).locale as Locale);
  return <Reports />;
}
