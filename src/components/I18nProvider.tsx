"use client";

import { createContext, useContext } from "react";
import { fill, getDictionary, type Dictionary, type Locale } from "@/i18n/config";

interface I18n {
  locale: Locale;
  t: Dictionary;
  f: typeof fill;
}

const Ctx = createContext<I18n | null>(null);

export function I18nProvider({ locale, children }: { locale: Locale; children: React.ReactNode }) {
  return <Ctx.Provider value={{ locale, t: getDictionary(locale), f: fill }}>{children}</Ctx.Provider>;
}

export function useI18n(): I18n {
  const v = useContext(Ctx);
  if (!v) throw new Error("useI18n outside I18nProvider");
  return v;
}

export function errorText(t: Dictionary, code: string): string {
  const map: Record<string, string> = {
    network: t.errors.network,
    not_found: t.errors.notFound,
    rate_limited: t.errors.rateLimited,
    too_large: t.errors.tooLarge,
    request_too_large: t.errors.tooLarge,
    device_missing: t.errors.deviceMissing,
    device_token_required: t.errors.deviceMissing,
  };
  return map[code] ?? t.errors.generic;
}
