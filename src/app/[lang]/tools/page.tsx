import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { CatalogBrowser } from "@/components/CatalogBrowser";
import { Container, PageHeader } from "@/components/ui";
import { getDictionary, isLocale } from "@/i18n/config";
import { categories, summaries, tools } from "@/lib/catalog";
import { pageMeta } from "@/lib/seo";

export async function generateMetadata({ params }: PageProps<"/[lang]/tools">): Promise<Metadata> {
  const { lang } = await params;
  if (!isLocale(lang)) return {};
  const t = getDictionary(lang);
  return pageMeta(lang, "/tools", t.meta.tools, t.meta.toolsDesc);
}

// What each tool asks you to enter: its required columns, or its settings when it has no table.
const needs = Object.fromEntries(
  tools.map((tool) => {
    const cols = tool.inputs_schema.columns.filter((c) => c.required);
    const list = cols.length ? cols : tool.inputs_schema.params.slice(0, 3);
    return [tool.slug, list.map((c) => c.label)];
  }),
);

export default async function ToolsPage({ params }: PageProps<"/[lang]/tools">) {
  const { lang } = await params;
  if (!isLocale(lang)) notFound();
  const t = getDictionary(lang);
  return (
    <>
      <PageHeader title={t.catalog.title} lead={t.catalog.lead} />
      <Container className="pb-10">
        <CatalogBrowser tools={summaries} categories={categories} needs={needs} />
      </Container>
    </>
  );
}
