import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { LibrarySearch } from "@/components/library/library";
import type { Locale } from "@/i18n/routing";

type Props = PageProps<"/[locale]/features/library">;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const t = await getTranslations({ locale: (await params).locale as Locale });
  return { title: t("features.library.name"), description: t("features.library.about") };
}

export default async function LibraryPage({ params }: Props) {
  setRequestLocale((await params).locale as Locale);
  return <LibrarySearch />;
}
