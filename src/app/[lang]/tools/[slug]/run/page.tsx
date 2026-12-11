import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { RunTool } from "@/components/RunTool";
import { Container } from "@/components/ui";
import { fill, getDictionary, isLocale, locales } from "@/i18n/config";
import { toolBySlug, tools } from "@/lib/catalog";
import { pageMeta } from "@/lib/seo";

export function generateStaticParams() {
  return locales.flatMap((lang) => tools.map((t) => ({ lang, slug: t.slug })));
}

export async function generateMetadata({ params }: PageProps<"/[lang]/tools/[slug]/run">): Promise<Metadata> {
  const { lang, slug } = await params;
  const tool = toolBySlug(slug);
  if (!isLocale(lang) || !tool) return {};
  const t = getDictionary(lang);
  return pageMeta(lang, `/tools/${slug}/run`, fill(t.run.title, { tool: tool.name[lang] }), tool.description[lang], { noindex: true });
}

export default async function RunPage({ params }: PageProps<"/[lang]/tools/[slug]/run">) {
  const { lang, slug } = await params;
  const tool = toolBySlug(slug);
  if (!isLocale(lang) || !tool) notFound();
  const t = getDictionary(lang);
  return (
    <Container className="py-10">
      <Link href={`/${lang}/tools/${slug}`} className="text-sm text-accent-strong hover:underline">
        {tool.name[lang]}
      </Link>
      <h1 className="mt-2 text-[1.75rem] font-semibold sm:text-[2rem]">{fill(t.run.title, { tool: tool.name[lang] })}</h1>
      <p className="mt-2 mb-8 max-w-3xl text-ink-2">{t.run.lead}</p>
      <RunTool tool={tool} />
    </Container>
  );
}
