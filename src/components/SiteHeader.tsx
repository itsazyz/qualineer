"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { useI18n } from "./I18nProvider";
import { LanguageToggle } from "./LanguageToggle";
import { ThemeToggle } from "./ThemeToggle";
import { Icon, Logo } from "./ui";

export function SiteHeader() {
  const { locale, t } = useI18n();
  const pathname = usePathname() ?? "";
  const [open, setOpen] = useState(false);
  const base = `/${locale}`;
  const links = [
    { href: `${base}/tools`, label: t.nav.tools, icon: "grid" },
    { href: `${base}/cases`, label: t.nav.cases, icon: "folder" },
    { href: `${base}/help`, label: t.nav.help, icon: "help" },
  ];
  const isActive = (href: string) => pathname === href || pathname.startsWith(href + "/");

  // Escape closes the mobile menu; following a link closes it too.
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open]);

  return (
    <header className="sticky top-0 z-20 border-b border-line bg-surface">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:absolute focus:start-3 focus:top-3 focus:z-50 focus:rounded-q focus:bg-ink focus:px-4 focus:py-2 focus:text-bg"
      >
        {t.nav.skip}
      </a>
      <div className="mx-auto flex h-16 max-w-6xl items-center gap-3 px-4 sm:px-6">
        <Logo href={base} />
        <nav aria-label={t.nav.menu} className="ms-8 hidden items-center gap-1 md:flex">
          {links.map((l) => (
            <Link key={l.href} href={l.href} aria-current={isActive(l.href) ? "page" : undefined} className="q-nav-link">
              {l.label}
            </Link>
          ))}
        </nav>
        <div className="ms-auto flex items-center gap-1 sm:gap-2">
          <ThemeToggle />
          <LanguageToggle />
          <Link href={`${base}/start`} className="q-btn q-btn-primary q-btn-sm hidden sm:inline-flex">
            <Icon name="plus" size={18} />
            {t.nav.start}
          </Link>
          <button
            type="button"
            className="q-btn q-btn-ghost q-btn-sm px-2.5 text-ink md:hidden"
            aria-expanded={open}
            aria-controls="mobile-nav"
            onClick={() => setOpen((v) => !v)}
          >
            <Icon name={open ? "close" : "menu"} size={22} />
            <span className="sr-only">{t.nav.menu}</span>
          </button>
        </div>
      </div>
      {open && (
        <nav id="mobile-nav" aria-label={t.nav.menu} className="absolute inset-x-0 top-full z-30 border-b border-line bg-surface shadow-[var(--q-shadow-raise)] md:hidden">
          <ul className="mx-auto max-w-6xl px-4 py-3">
            {links.map((l) => (
              <li key={l.href}>
                <Link
                  href={l.href}
                  onClick={() => setOpen(false)}
                  aria-current={isActive(l.href) ? "page" : undefined}
                  className={`flex min-h-[48px] items-center gap-3 rounded-q px-3 font-medium ${isActive(l.href) ? "bg-accent-soft text-accent-strong" : "text-ink-2 hover:bg-surface-2"}`}
                >
                  <Icon name={l.icon} size={20} />
                  {l.label}
                </Link>
              </li>
            ))}
            <li className="mt-2 border-t border-line pt-3">
              <Link href={`${base}/start`} onClick={() => setOpen(false)} className="q-btn q-btn-primary w-full">
                <Icon name="plus" size={18} />
                {t.nav.start}
              </Link>
            </li>
          </ul>
        </nav>
      )}
    </header>
  );
}
