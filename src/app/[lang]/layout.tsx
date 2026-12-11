import type { Metadata, Viewport } from "next";
import { IBM_Plex_Sans, IBM_Plex_Sans_Arabic } from "next/font/google";
import { notFound } from "next/navigation";
import { Suspense } from "react";
import "../globals.css";
import { I18nProvider } from "@/components/I18nProvider";
import { MotionObserver } from "@/components/Motion";
import { SiteFooter } from "@/components/SiteFooter";
import { SiteHeader } from "@/components/SiteHeader";
import { THEME_SCRIPT } from "@/lib/theme";
import { dirOf, getDictionary, isLocale, locales } from "@/i18n/config";
import { SITE_URL, pageMeta } from "@/lib/seo";

const plex = IBM_Plex_Sans({ subsets: ["latin"], weight: ["400", "500", "600", "700"], variable: "--font-plex", display: "swap" });
const plexArabic = IBM_Plex_Sans_Arabic({ subsets: ["arabic"], weight: ["400", "500", "600", "700"], variable: "--font-plex-ar", display: "swap" });

export function generateStaticParams() {
  return locales.map((lang) => ({ lang }));
}

export const viewport: Viewport = {
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#0E6B4A" },
    { media: "(prefers-color-scheme: dark)", color: "#0d1411" },
  ],
  width: "device-width",
  initialScale: 1,
};

export async function generateMetadata({ params }: LayoutProps<"/[lang]">): Promise<Metadata> {
  const { lang } = await params;
  if (!isLocale(lang)) return {};
  const t = getDictionary(lang);
  return {
    metadataBase: new URL(SITE_URL),
    ...pageMeta(lang, "", t.meta.title, t.meta.description),
    title: { default: t.meta.title, template: "%s · Qualineer" },
    applicationName: "Qualineer",
  };
}

export default async function RootLayout({ children, params }: LayoutProps<"/[lang]">) {
  const { lang } = await params;
  if (!isLocale(lang)) notFound();
  return (
    <html lang={lang} dir={dirOf(lang)} className={`${plex.variable} ${plexArabic.variable} h-full antialiased`} suppressHydrationWarning>
      <head>
        {/* Applies the saved colour theme and enables scroll motion before the first paint (no flash). */}
        <script dangerouslySetInnerHTML={{ __html: THEME_SCRIPT }} />
      </head>
      <body className="flex min-h-full flex-col">
        <I18nProvider locale={lang}>
          <Suspense fallback={<div className="h-16 border-b border-line bg-surface" />}>
            <SiteHeader />
          </Suspense>
          <main id="main" className="flex-1">
            {children}
          </main>
          <SiteFooter locale={lang} />
          {/* reads the URL (re-scans on navigation), so it must sit inside Suspense under Cache Components */}
          <Suspense fallback={null}>
            <MotionObserver />
          </Suspense>
        </I18nProvider>
      </body>
    </html>
  );
}
