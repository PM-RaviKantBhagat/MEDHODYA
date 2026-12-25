import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { LifeJourneyView } from "@/components/life-journey/life-journey";
import type { Locale } from "@/i18n/routing";

type Props = PageProps<"/[locale]/features/life-journey">;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const t = await getTranslations({ locale: (await params).locale as Locale });
  return { title: t("features.life-journey.name"), description: t("features.life-journey.about") };
}

export default async function LifeJourneyPage({ params }: Props) {
  setRequestLocale((await params).locale as Locale);
  return <main className="page py-10"><div className="narrow flex flex-col gap-6"><LifeJourneyView /></div></main>;
}
