import "@fontsource-variable/anek-devanagari/wdth.css";
import "../globals.css";
import type { Metadata, Viewport } from "next";
import { hasLocale, NextIntlClientProvider } from "next-intl";
import { getTranslations, setRequestLocale } from "next-intl/server";
import { notFound } from "next/navigation";
import { Footer } from "@/components/footer";
import { Header } from "@/components/header";
import { routing } from "@/i18n/routing";
import { SessionProvider } from "@/lib/session";

export const viewport: Viewport = { themeColor: "#17185a" };
export const generateStaticParams = () => routing.locales.map((locale) => ({ locale }));

export async function generateMetadata({ params }: LayoutProps<"/[locale]">): Promise<Metadata> {
  const { locale } = await params;
  if (!hasLocale(routing.locales, locale)) return {};
  const t = await getTranslations({ locale });
  return {
    title: { default: t("meta.title"), template: `%s | ${t("brand")}` },
    description: t("meta.description"),
    robots: { index: false }, // until public launch
  };
}

export default async function Layout({ children, params }: LayoutProps<"/[locale]">) {
  const { locale } = await params;
  if (!hasLocale(routing.locales, locale)) notFound();
  setRequestLocale(locale);
  const t = await getTranslations("nav");
  return (
    <html lang={locale}>
      <body>
        <NextIntlClientProvider>
          <SessionProvider>
            <a href="#content" className="link sr-only bg-ground p-3 focus:not-sr-only">
              {t("skip")}
            </a>
            <Header />
            <main id="content" tabIndex={-1} className="grow outline-none">
              {children}
            </main>
            <Footer />
          </SessionProvider>
        </NextIntlClientProvider>
      </body>
    </html>
  );
}
