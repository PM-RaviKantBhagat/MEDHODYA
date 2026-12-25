import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { Matching } from "@/components/matching/matching";
import type { Locale } from "@/i18n/routing";

type Props = PageProps<"/[locale]/features/marriage">;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const t = await getTranslations({ locale: (await params).locale as Locale });
  return { title: t("features.marriage.name"), description: t("features.marriage.about") };
}

export default async function MarriagePage({ params }: Props) {
  setRequestLocale((await params).locale as Locale);
  return <Matching />;
}
