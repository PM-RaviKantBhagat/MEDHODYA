import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { MuhuratSearch } from "@/components/muhurat/muhurat";
import type { Locale } from "@/i18n/routing";

type Props = PageProps<"/[locale]/features/muhurat">;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const t = await getTranslations({ locale: (await params).locale as Locale });
  return { title: t("features.muhurat.name"), description: t("features.muhurat.about") };
}

export default async function MuhuratPage({ params }: Props) {
  setRequestLocale((await params).locale as Locale);
  return <MuhuratSearch />;
}
