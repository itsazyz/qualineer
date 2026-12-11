import Link from "next/link";
import { getDictionary, type Locale } from "@/i18n/config";
import { Container, Logo } from "./ui";

export function SiteFooter({ locale }: { locale: Locale }) {
  const t = getDictionary(locale);
  const b = `/${locale}`;
  const cols = [
    { h: t.footer.product, links: [[`${b}/start`, t.footer.start], [`${b}/tools`, t.footer.tools], [`${b}/methodology`, t.footer.methodology]] },
    { h: t.footer.company, links: [[`${b}/about`, t.footer.about], [`${b}/help`, t.footer.help], [`${b}/privacy`, t.footer.privacy], [`${b}/contact`, t.footer.contact]] },
  ];
  return (
    <footer className="mt-20 bg-deep text-[#d5e3da]">
      <Container className="grid gap-10 py-12 sm:grid-cols-[2fr_1fr_1fr]">
        <div className="space-y-4">
          <Logo href={b} tone="light" />
          <p className="max-w-sm text-[0.9375rem] text-[#d5e3da]">{t.footer.tagline}</p>
          <p className="max-w-sm text-xs leading-relaxed text-[#9db8a8]">{t.footer.note}</p>
        </div>
        {cols.map((c) => (
          <nav key={c.h} aria-label={c.h}>
            <p className="mb-3 text-sm font-semibold text-white">{c.h}</p>
            <ul className="space-y-1 text-sm">
              {c.links.map(([href, label]) => (
                <li key={href}>
                  <Link href={href} className="inline-flex min-h-[32px] items-center rounded text-[#e8f1eb] underline-offset-4 hover:underline focus-visible:outline-white">
                    {label}
                  </Link>
                </li>
              ))}
            </ul>
          </nav>
        ))}
      </Container>
      <div className="border-t border-white/10">
        <Container className="flex flex-wrap items-center justify-between gap-2 py-4 text-xs text-[#9db8a8]">
          <span>© 2026 Qualineer</span>
          <span dir="ltr">ISO 10009:2024</span>
        </Container>
      </div>
    </footer>
  );
}
