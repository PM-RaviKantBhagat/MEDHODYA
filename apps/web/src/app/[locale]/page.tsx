import { useTranslations } from "next-intl";
import { setRequestLocale } from "next-intl/server";
import { use } from "react";
import { SkyNow } from "@/components/sky/now";
import { Link } from "@/i18n/navigation";
import type { Locale } from "@/i18n/routing";
import { FEATURES, PLANNED } from "@/lib/features";
import { TEST_SITE } from "@/lib/site";

const HOUSES = [
  { feature: "kundli", place: "left-1/4 top-0" },
  { feature: "panchang", place: "left-0 top-1/4" },
  { feature: "career", place: "left-1/2 top-1/4" },
  { feature: "marriage", place: "left-1/4 top-1/2" },
] as const;

const NOW = ["kundli", "marriage", "panchang", "muhurat", "library", "companion", "account", "language", "export", "delete"] as const;
const NEEDS_ACCOUNT: readonly string[] = ["account", "export", "delete"];

export default function Home({ params }: PageProps<"/[locale]">) {
  setRequestLocale(use(params).locale as Locale);
  const t = useTranslations();
  return (
    <>
      <SkyNow>
        <h1 className="max-w-[11ch] text-title">{t("home.title")}</h1>
        <p className="max-w-[26ch] text-xl sm:text-2xl">{t("home.lead")}</p>
        <Link href="/features/kundli" className="button">
          {t("home.start")}
        </Link>
      </SkyNow>

      <section className="paper mt-20">
        <div className="page grid items-center gap-x-16 gap-y-12 py-16 lg:grid-cols-[34rem_1fr] lg:py-24">
          <nav className="chart mx-auto" aria-label={t("home.chartLabel")}>
            <svg className="chart-lines" viewBox="0 0 100 100" aria-hidden="true">
              <path d="M.5 .5H99.5V99.5H.5Z" />
              <path d="M.5 .5L99.5 99.5M99.5 .5L.5 99.5" />
              <path d="M50 .5L99.5 50L50 99.5L.5 50Z" />
            </svg>
            {HOUSES.map(({ feature, place }) => (
              <Link
                key={feature}
                href={`/features/${feature}`}
                className={`chart-house ${place}`}
                data-ready={!PLANNED.includes(feature) || undefined}
              >
                {t(`features.${feature}.name`)}
                {PLANNED.includes(feature) && <small>{t("unavailable.status")}</small>}
              </Link>
            ))}
          </nav>
          <div>
            <h2>{t("home.partsTitle")}</h2>
            <dl className="mt-6 divide-y divide-ink/30">
              {FEATURES.map((f) => (
                <div key={f} className="py-3.5">
                  <dt className="flex flex-wrap items-baseline gap-x-3">
                    <Link href={`/features/${f}`} className="link text-xl font-bold">
                      {t(`features.${f}.name`)}
                    </Link>
                    {PLANNED.includes(f) && <span className="text-sm">{t("unavailable.status")}</span>}
                  </dt>
                  <dd className="mt-0.5 max-w-[52ch]">{t(`features.${f}.about`)}</dd>
                </div>
              ))}
            </dl>
          </div>
        </div>
      </section>

      <div className="page grid gap-x-16 gap-y-14 pt-20 lg:grid-cols-[1.25fr_1fr]">
        <section>
          <h2>{t("home.workingTitle")}</h2>
          <p className="mt-4 text-xl leading-relaxed">{t("home.intro")}</p>
          <p className="mt-3 text-xl font-bold text-haldi">{t("home.free")}</p>
        </section>
        <section>
          <h2>{t("home.nowTitle")}</h2>
          <ul className="mt-4 flex list-disc flex-col gap-2 pl-5 marker:text-haldi">
            {NOW.filter((key) => !TEST_SITE || !NEEDS_ACCOUNT.includes(key)).map((key) => (
              <li key={key}>{t(`home.now.${key}`)}</li>
            ))}
          </ul>
        </section>
        <section className="notice lg:col-span-2">
          <h2 className="text-2xl">{t("home.beliefTitle")}</h2>
          <p className="mt-2">{t("home.belief")}</p>
        </section>
      </div>
    </>
  );
}
