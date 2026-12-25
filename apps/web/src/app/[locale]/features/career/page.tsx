import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { CareerAnalysis } from "@/components/career/career-analysis";
import type { Locale } from "@/i18n/routing";

type Props = PageProps<"/[locale]/features/career">;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const t = await getTranslations({ locale: (await params).locale as Locale });
  return { title: t("features.career.name"), description: t("features.career.about") };
}

export default async function CareerPage({ params }: Props) {
  setRequestLocale((await params).locale as Locale);
  return <main className="page py-10"><div className="narrow flex flex-col gap-6"><CareerAnalysis /></div></main>;
}
