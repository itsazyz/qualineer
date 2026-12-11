import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { Suspense } from "react";
import { Container, PageSkeleton } from "@/components/ui";
import { Wizard } from "@/components/Wizard";
import { getDictionary, isLocale } from "@/i18n/config";
import { pageMeta } from "@/lib/seo";

export async function generateMetadata({ params }: PageProps<"/[lang]/start">): Promise<Metadata> {
  const { lang } = await params;
  if (!isLocale(lang)) return {};
  const t = getDictionary(lang);
  return pageMeta(lang, "/start", t.meta.start, t.meta.startDesc);
}

export default async function StartPage({ params }: PageProps<"/[lang]/start">) {
  const { lang } = await params;
  if (!isLocale(lang)) notFound();
  return (
    <Suspense
      fallback={
        <Container className="py-10">
          <PageSkeleton />
        </Container>
      }
    >
      <Wizard />
    </Suspense>
  );
}
