"use client";

import { usePathname } from "next/navigation";
import { LANG_COOKIE, otherLocale } from "@/i18n/config";
import { useI18n } from "./I18nProvider";
import { Icon } from "./ui";

// Plain link on purpose: each language has its own root layout (lang/dir), so a full load is correct.
export function LanguageToggle() {
  const { locale, t } = useI18n();
  const pathname = usePathname() ?? `/${locale}`;
  const target = otherLocale(locale);
  const href = pathname.replace(/^\/(en|ar)(?=\/|$)/, `/${target}`);
  return (
    <a
      href={href}
      hrefLang={target}
      lang={target}
      aria-label={t.nav.languageLabel}
      className="q-btn q-btn-ghost q-btn-sm gap-1.5 px-2.5 text-ink-2 hover:text-accent-strong"
      onClick={(e) => {
        e.preventDefault();
        document.cookie = `${LANG_COOKIE}=${target}; path=/; max-age=31536000; samesite=lax`;
        window.location.assign(href + window.location.search);
      }}
    >
      <Icon name="globe" size={18} />
      <span>{t.nav.language}</span>
    </a>
  );
}
