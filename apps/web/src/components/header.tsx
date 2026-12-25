"use client";

import { useLocale, useTranslations } from "next-intl";
import { useEffect, useRef } from "react";
import { Link, usePathname, useRouter } from "@/i18n/navigation";
import { routing } from "@/i18n/routing";
import { FEATURES, PLANNED } from "@/lib/features";
import { useSession } from "@/lib/session";
import { TEST_SITE } from "@/lib/site";
import { supabase } from "@/lib/supabase";

export function Header() {
  const t = useTranslations();
  const locale = useLocale();
  const pathname = usePathname();
  const router = useRouter();
  const session = useSession();
  const menu = useRef<HTMLDetailsElement>(null);

  // Client-side navigation keeps the header mounted, so close the menu when the page changes.
  useEffect(() => menu.current?.removeAttribute("open"), [pathname]);

  async function signOut() {
    await supabase.auth.signOut({ scope: "local" });
    router.push("/");
  }

  return (
    <header className="relative z-20">
      {TEST_SITE && <p className="max-w-none bg-ground/80 px-5 py-2 text-center text-sm">{t("testSite")}</p>}
      <div className="page flex flex-wrap items-center gap-x-1 py-3 sm:gap-x-4">
        <Link href="/" className="mr-auto text-xl font-extrabold tracking-tight [font-stretch:122%] sm:text-2xl">
          {t("brand")}
        </Link>
        <nav aria-label={t("nav.language")} className="flex">
          {routing.locales.map((l) => (
            <Link
              key={l}
              href={pathname}
              locale={l}
              lang={l}
              aria-current={l === locale ? "true" : undefined}
              className="pill rounded-full px-2.5 pb-1 [--pad:0.25rem] underline-offset-4 hover:underline aria-[current]:bg-ground/70 aria-[current]:font-semibold max-[400px]:aria-[current]:hidden sm:px-3.5"
            >
              {t(`languages.${l}`)}
            </Link>
          ))}
        </nav>
        <details ref={menu} className="group" onKeyDown={(e) => e.key === "Escape" && menu.current?.removeAttribute("open")}>
          <summary className="list-none pill rounded-full bg-ground/70 px-4 pb-1 [--pad:0.25rem] font-semibold hover:bg-ground [&::-webkit-details-marker]:hidden">
            {t("nav.menu")}
          </summary>
          <div className="absolute inset-x-0 z-10 mt-3 bg-ground shadow-[0_30px_60px_rgb(10_0_20/0.6)]">
            <div className="page grid gap-8 py-8 sm:grid-cols-[2fr_1fr]">
              <nav aria-label={t("nav.main")}>
                <ul className="grid gap-x-6 sm:grid-cols-2">
                  {FEATURES.map((f) => (
                    <li key={f}>
                      <Link href={`/features/${f}`} className="flex flex-wrap items-baseline gap-x-3 py-2.5">
                        <span className="text-xl font-semibold underline-offset-4 hover:underline">{t(`features.${f}.name`)}</span>
                        {PLANNED.includes(f) && <span className="text-sm text-soft">{t("unavailable.status")}</span>}
                      </Link>
                    </li>
                  ))}
                </ul>
              </nav>
              {!TEST_SITE && (
                <nav aria-label={t("nav.account")} className="flex flex-col items-start gap-3">
                  {session.status === "signedIn" ? (
                    <>
                      <Link href="/settings" className="link">
                        {t("nav.settings")}
                      </Link>
                      <button type="button" className="link" onClick={signOut}>
                        {t("nav.signOut")}
                      </button>
                    </>
                  ) : (
                    <>
                      <Link href="/sign-in" className="link">
                        {t("nav.signIn")}
                      </Link>
                      <Link href="/sign-up" className="link">
                        {t("nav.signUp")}
                      </Link>
                    </>
                  )}
                </nav>
              )}
            </div>
          </div>
        </details>
      </div>
    </header>
  );
}
