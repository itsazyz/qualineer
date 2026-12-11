import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { Container, PageHeader } from "@/components/ui";
import { getDictionary, isLocale } from "@/i18n/config";
import { pageMeta } from "@/lib/seo";

const CONTACT_EMAIL = process.env.NEXT_PUBLIC_CONTACT_EMAIL ?? "contact@qualineer.app";

export async function generateMetadata({ params }: PageProps<"/[lang]/contact">): Promise<Metadata> {
  const { lang } = await params;
  if (!isLocale(lang)) return {};
  const page = getDictionary(lang).pages.contact;
  return pageMeta(lang, "/contact", page.title, page.lead);
}

export default async function ContactPage({ params }: PageProps<"/[lang]/contact">) {
  const { lang } = await params;
  if (!isLocale(lang)) notFound();
  const page = getDictionary(lang).pages.contact;
  return (
    <>
      <PageHeader title={page.title} lead={page.lead} />
      <Container className="py-8 sm:py-10">
        <div className="q-card max-w-3xl p-6 sm:p-8">
          <p className="text-sm text-muted">{page.email}</p>
          <a href={`mailto:${CONTACT_EMAIL}`} className="num mt-1 inline-block text-lg font-semibold text-accent-strong hover:underline">
            {CONTACT_EMAIL}
          </a>
          <p className="mt-6 font-semibold">{page.include}</p>
          <ul className="mt-2 list-disc space-y-1 ps-5 text-ink-2">
            {page.list.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </div>
      </Container>
    </>
  );
}
