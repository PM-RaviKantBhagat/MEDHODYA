import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { Desk } from "@/components/review/desk";
import type { Locale } from "@/i18n/routing";

type Props = PageProps<"/[locale]/review">;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const t = await getTranslations({ locale: (await params).locale as Locale });
  return { title: t("review.title"), description: t("review.intro") };
}

export default async function ReviewPage({ params }: Props) {
  setRequestLocale((await params).locale as Locale);
  return <Desk />;
}
