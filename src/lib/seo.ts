import type { Metadata } from "next";
import { locales, type Locale } from "@/i18n/config";

function siteUrl(): string {
  const raw = (process.env.NEXT_PUBLIC_SITE_URL ?? "").replace(/[﻿\s]/g, "").replace(/\/+$/, "");
  const vercel = process.env.VERCEL_PROJECT_PRODUCTION_URL ? `https://${process.env.VERCEL_PROJECT_PRODUCTION_URL}` : "";
  for (const candidate of [raw, vercel]) {
    try {
      if (candidate) return new URL(candidate).origin;
    } catch {
      /* ignore malformed values and fall through */
    }
  }
  return "http://localhost:43154";
}

export const SITE_URL = siteUrl();

/** Per-route metadata with canonical URL and hreflang alternates for both languages. */
export function pageMeta(locale: Locale, path: string, title: string, description: string, opts: { noindex?: boolean } = {}): Metadata {
  const languages: Record<string, string> = Object.fromEntries(locales.map((l) => [l, `/${l}${path}`]));
  languages["x-default"] = `/en${path}`;
  return {
    title,
    description,
    alternates: { canonical: `/${locale}${path}`, languages },
    openGraph: {
      title,
      description,
      siteName: "Qualineer",
      type: "website",
      locale: locale === "ar" ? "ar_SA" : "en_US",
      url: `/${locale}${path}`,
    },
    twitter: { card: "summary_large_image", title, description },
    robots: opts.noindex ? { index: false, follow: false } : undefined,
  };
}
