import { useTranslations } from "next-intl";
import { setRequestLocale } from "next-intl/server";
import { use } from "react";
import { Link } from "@/i18n/navigation";
import type { Locale } from "@/i18n/routing";
import { PLANNED } from "@/lib/features";
import { TEST_SITE } from "@/lib/site";

const HOUSES = [
  { feature: "kundli", place: "left-1/4 top-0" },
  { feature: "panchang", place: "left-0 top-1/4" },
  { feature: "career", place: "left-1/2 top-1/4" },
  { feature: "marriage", place: "left-1/4 top-1/2" },
] as const;

const NOW = (["kundli", "panchang", "account", "language", "export", "delete"] as const).filter(
  (key) => !TEST_SITE || (key !== "account" && key !== "export" && key !== "delete"),
);

export default function Home({ params }: PageProps<"/[locale]">) {
  setRequestLocale(use(params).locale as Locale);
  const t = useTranslations();
  return (
    <>
      <section className="bg-haldi">
        <div className="page grid items-center gap-x-12 gap-y-10 py-12 md:grid-cols-[1.1fr_1fr] md:py-16">
          <div className="flex flex-col items-start gap-5">
            <h1 className="text-title">{t("home.title")}</h1>
            <p className="text-lg">{t("home.intro")}</p>
            <p>{t("home.free")}</p>
            <div className="flex flex-wrap gap-3">
              <Link href="/features/kundli" className="button">
                {t("home.start")}
              </Link>
              {!TEST_SITE && (
                <Link href="/sign-up" className="button button-quiet">
                  {t("nav.signUp")}
                </Link>
              )}
            </div>
          </div>
          <div className="flex flex-col items-center gap-4">
            <nav className="chart" aria-label={t("home.chartLabel")}>
              <svg className="chart-lines" viewBox="0 0 100 100" aria-hidden="true">
                <path pathLength="1" d="M1 1H99V99H1Z" />
                <path pathLength="1" d="M1 1L99 99M99 1L1 99" />
                <path pathLength="1" d="M50 1L99 50L50 99L1 50Z" />
              </svg>
              {HOUSES.map(({ feature, place }) => (
                <Link key={feature} href={`/features/${feature}`} className={`chart-house ${place} ${feature === "kundli" ? "bg-white" : ""}`}>
                  {t(`features.${feature}.name`)}
                </Link>
              ))}
            </nav>
            <p className="max-w-[30rem]">{t("home.chartNote")}</p>
          </div>
        </div>
      </section>
      <div className="page grid gap-x-12 gap-y-14 pt-16 md:grid-cols-[1fr_1.6fr]">
        <section>
          <h2>{t("home.nowTitle")}</h2>
          <ul className="mt-4 flex list-[square] flex-col gap-2 pl-5 marker:text-leaf">
            {NOW.map((key) => (
              <li key={key}>{t(`home.now.${key}`)}</li>
            ))}
          </ul>
        </section>
        <section>
          <h2>{t("home.laterTitle")}</h2>
          <dl className="mt-4 divide-y divide-line">
            {PLANNED.map((f) => (
              <div key={f} className="grid gap-x-6 py-3 sm:grid-cols-[11rem_1fr]">
                <dt className="font-semibold">
                  <Link href={`/features/${f}`} className="link">
                    {t(`features.${f}.name`)}
                  </Link>
                </dt>
                <dd>{t(`features.${f}.about`)}</dd>
              </div>
            ))}
          </dl>
        </section>
        <section className="md:col-start-2">
          <h2>{t("home.beliefTitle")}</h2>
          <p className="mt-2">{t("home.belief")}</p>
        </section>
      </div>
    </>
  );
}
