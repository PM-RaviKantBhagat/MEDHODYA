import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import type { Locale } from "@/i18n/routing";
import { LegalPage } from "@/components/legal-page";

type Props = PageProps<"/[locale]/privacy">;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const t = await getTranslations({ locale: (await params).locale as Locale });
  return { title: t("legal.privacyTitle") };
}

export default async function Page({ params }: Props) {
  setRequestLocale((await params).locale as Locale);
  return <LegalPage document="privacy" />;
}
