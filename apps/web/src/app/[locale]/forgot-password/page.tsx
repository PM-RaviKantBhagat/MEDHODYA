import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import type { Locale } from "@/i18n/routing";
import { Forgot } from "./forgot";

type Props = PageProps<"/[locale]/forgot-password">;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const t = await getTranslations({ locale: (await params).locale as Locale });
  return { title: t("forgot.title") };
}

export default async function Page({ params }: Props) {
  setRequestLocale((await params).locale as Locale);
  return <Forgot />;
}
