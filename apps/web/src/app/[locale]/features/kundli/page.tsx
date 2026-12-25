import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { Kundli } from "@/components/kundli/kundli";
import type { Locale } from "@/i18n/routing";

type Props = PageProps<"/[locale]/features/kundli">;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const t = await getTranslations({ locale: (await params).locale as Locale });
  return { title: t("features.kundli.name"), description: t("features.kundli.about") };
}

export default async function KundliPage({ params }: Props) {
  setRequestLocale((await params).locale as Locale);
  return <Kundli />;
}
