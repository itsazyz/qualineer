import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Container, Icon, PageHeader } from "@/components/ui";
import { getDictionary, isLocale } from "@/i18n/config";
import { pageMeta } from "@/lib/seo";

export async function generateMetadata({ params }: PageProps<"/[lang]/help">): Promise<Metadata> {
  const { lang } = await params;
  if (!isLocale(lang)) return {};
  const page = getDictionary(lang).pages.help;
  return pageMeta(lang, "/help", page.title, page.lead);
}

export default async function HelpPage({ params }: PageProps<"/[lang]/help">) {
  const { lang } = await params;
  if (!isLocale(lang)) notFound();
  const t = getDictionary(lang);
  const page = t.pages.help;
  return (
    <>
      <PageHeader title={page.title} lead={page.lead} />
      <Container className="py-8 sm:py-10">
        <div className="max-w-3xl divide-y divide-line rounded-q-lg border border-line bg-surface">
          {page.faq.map((item) => (
            <details key={item.q} className="group px-5 py-1">
              <summary className="flex min-h-[52px] cursor-pointer list-none items-center justify-between gap-4 py-3 font-semibold [&::-webkit-details-marker]:hidden">
                {item.q}
                <Icon name="plus" size={20} className="text-accent transition-transform duration-150 group-open:rotate-45" />
              </summary>
              <p className="pb-4 text-ink-2">{item.a}</p>
            </details>
          ))}
        </div>
        <p className="mt-8 flex flex-wrap gap-x-6 gap-y-2">
          <Link href={`/${lang}/contact`} className="q-link">
            {t.footer.contact}
          </Link>
          <Link href={`/${lang}/methodology`} className="q-link">
            {t.footer.methodology}
          </Link>
        </p>
      </Container>
    </>
  );
}
