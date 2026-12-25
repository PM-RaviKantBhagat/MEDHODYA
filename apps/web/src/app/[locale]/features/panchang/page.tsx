import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { PanchangDay } from "@/components/panchang/panchang";
import type { Locale } from "@/i18n/routing";

type Props = PageProps<"/[locale]/features/panchang">;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const t = await getTranslations({ locale: (await params).locale as Locale });
  return { title: t("features.panchang.name"), description: t("features.panchang.about") };
}

export default async function PanchangPage({ params }: Props) {
  setRequestLocale((await params).locale as Locale);
  return <PanchangDay />;
}
