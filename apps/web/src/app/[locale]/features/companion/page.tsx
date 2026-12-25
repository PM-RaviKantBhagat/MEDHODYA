import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { CompanionChat } from "@/components/companion/companion";
import type { Locale } from "@/i18n/routing";

type Props = PageProps<"/[locale]/features/companion">;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const t = await getTranslations({ locale: (await params).locale as Locale });
  return { title: t("features.companion.name"), description: t("features.companion.about") };
}

export default async function CompanionPage({ params }: Props) {
  setRequestLocale((await params).locale as Locale);
  return <CompanionChat />;
}
