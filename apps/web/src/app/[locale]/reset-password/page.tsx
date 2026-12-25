import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import type { Locale } from "@/i18n/routing";
import { Reset } from "./reset";

type Props = PageProps<"/[locale]/reset-password">;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const t = await getTranslations({ locale: (await params).locale as Locale });
  return { title: t("reset.title") };
}

export default async function Page({ params }: Props) {
  setRequestLocale((await params).locale as Locale);
  return <Reset />;
}
