import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import type { Locale } from "@/i18n/routing";
import { MessagePage } from "@/components/message-page";

type Props = PageProps<"/[locale]/account-deleted">;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const t = await getTranslations({ locale: (await params).locale as Locale });
  return { title: t("deleted.title") };
}

export default async function Page({ params }: Props) {
  setRequestLocale((await params).locale as Locale);
  return <MessagePage message="deleted" />;
}
