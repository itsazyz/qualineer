import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { CasesList } from "@/components/CasesViews";
import { getDictionary, isLocale } from "@/i18n/config";
import { toolNames } from "@/lib/names";
import { pageMeta } from "@/lib/seo";

export async function generateMetadata({ params }: PageProps<"/[lang]/cases">): Promise<Metadata> {
  const { lang } = await params;
  if (!isLocale(lang)) return {};
  const t = getDictionary(lang);
  return pageMeta(lang, "/cases", t.meta.cases, t.cases.lead, { noindex: true });
}

export default async function CasesPage({ params }: PageProps<"/[lang]/cases">) {
  const { lang } = await params;
  if (!isLocale(lang)) notFound();
  return <CasesList names={toolNames} />;
}
