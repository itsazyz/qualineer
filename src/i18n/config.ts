import ar from "./ar";
import en, { type Dictionary } from "./en";

export const locales = ["en", "ar"] as const;
export type Locale = (typeof locales)[number];
export const defaultLocale: Locale = "en";
export const LANG_COOKIE = "qualineer_lang";

export const isLocale = (value: string): value is Locale => (locales as readonly string[]).includes(value);
export const dirOf = (locale: Locale) => (locale === "ar" ? "rtl" : "ltr");
export const otherLocale = (locale: Locale): Locale => (locale === "ar" ? "en" : "ar");

const dictionaries: Record<Locale, Dictionary> = { en, ar };
export const getDictionary = (locale: Locale): Dictionary => dictionaries[locale];

/** Replaces {name} placeholders. */
export function fill(template: string, values: Record<string, string | number>): string {
  return template.replace(/\{(\w+)\}/g, (_, key) => String(values[key] ?? `{${key}}`));
}

export type { Dictionary };
export type L10n = { en: string; ar: string };
export const pick = (value: unknown, locale: Locale): string => {
  if (value && typeof value === "object" && "en" in value) {
    const v = value as L10n;
    return v[locale] ?? v.en;
  }
  return value == null ? "" : String(value);
};

/** Picks a count phrase. Arabic needs separate one/two/3–10/11+ forms; English uses the same text for few and many. */
export function plural(forms: { one: string; two: string; few: string; many: string }, n: number): string {
  const key = n === 1 ? "one" : n === 2 ? "two" : n >= 3 && n <= 10 ? "few" : "many";
  return fill(forms[key], { n });
}
