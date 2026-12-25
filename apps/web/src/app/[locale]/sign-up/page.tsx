import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import type { Locale } from "@/i18n/routing";
import { SignUp } from "./sign-up";

type Props = PageProps<"/[locale]/sign-up">;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const t = await getTranslations({ locale: (await params).locale as Locale });
  return { title: t("signUp.title") };
}

export default async function Page({ params }: Props) {
  setRequestLocale((await params).locale as Locale);
  return <SignUp />;
}
