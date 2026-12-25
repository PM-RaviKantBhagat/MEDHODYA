import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import type { Locale } from "@/i18n/routing";
import { SignIn } from "./sign-in";

type Props = PageProps<"/[locale]/sign-in">;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const t = await getTranslations({ locale: (await params).locale as Locale });
  return { title: t("signIn.title") };
}

export default async function Page({ params }: Props) {
  setRequestLocale((await params).locale as Locale);
  return <SignIn />;
}
