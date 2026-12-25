import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { notFound } from "next/navigation";
import { NarrowPage } from "@/components/narrow-page";
import { Link } from "@/i18n/navigation";
import type { Locale } from "@/i18n/routing";
import { PLANNED, type Feature } from "@/lib/features";

type Props = PageProps<"/[locale]/features/[feature]">;

export const generateStaticParams = () => PLANNED.map((feature) => ({ feature }));
const known = (name: string): name is Feature => (PLANNED as readonly string[]).includes(name);

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale, feature } = await params;
  const t = await getTranslations({ locale: locale as Locale });
  return known(feature) ? { title: t(`features.${feature}.name`) } : {};
}

export default async function FeaturePage({ params }: Props) {
  const { locale, feature } = await params;
  if (!known(feature)) notFound();
  setRequestLocale(locale as Locale);
  const t = await getTranslations();
  return (
    <NarrowPage title={t(`features.${feature}.name`)}>
      <p className="pill w-fit rounded-full bg-raised px-4 pb-1 [--pad:0.25rem] font-semibold">{t("unavailable.status")}</p>
      <p className="text-lg">{t(`features.${feature}.about`)}</p>
      <p>{t("unavailable.body")}</p>
      <p>
        <Link href="/" className="link">
          {t("unavailable.back")}
        </Link>
      </p>
    </NarrowPage>
  );
}
