"use client";

import Link from "next/link";
import { useI18n } from "@/components/I18nProvider";
import { Container } from "@/components/ui";

export default function NotFound() {
  const { locale, t } = useI18n();
  return (
    <Container className="max-w-2xl py-20 text-center">
      <p className="num text-5xl font-semibold text-accent">404</p>
      <h1 className="mt-4 text-[1.75rem] font-semibold sm:text-[2rem]">{t.notFound.title}</h1>
      <p className="mt-3 text-ink-2">{t.notFound.lead}</p>
      <div className="mt-8 flex flex-wrap items-center justify-center gap-4">
        <Link href={`/${locale}`} className="q-btn q-btn-primary">
          {t.notFound.home}
        </Link>
        <Link href={`/${locale}/tools`} className="font-semibold text-accent-strong hover:underline">
          {t.notFound.tools}
        </Link>
      </div>
    </Container>
  );
}
