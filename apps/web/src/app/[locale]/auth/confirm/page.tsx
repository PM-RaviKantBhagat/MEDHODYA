import type { Metadata } from "next";
import { getTranslations } from "next-intl/server";
import type { Locale } from "@/i18n/routing";
import { Confirm } from "./confirm";

type Props = PageProps<"/[locale]/auth/confirm">;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const t = await getTranslations({ locale: (await params).locale as Locale });
  return { title: t("confirm.emailTitle") };
}

export default async function Page({ searchParams }: Props) {
  const { token_hash: tokenHash, type } = await searchParams;
  return (
    <Confirm
      tokenHash={typeof tokenHash === "string" ? tokenHash : null}
      type={type === "email" || type === "recovery" ? type : null}
    />
  );
}
