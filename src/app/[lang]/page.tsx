import Link from "next/link";
import type { CSSProperties } from "react";
import { notFound } from "next/navigation";
import { ProcessSteps } from "@/components/Motion";
import { ParetoPreview } from "@/components/ParetoPreview";
import { catStyle, CategoryDot, Container, Icon, StatusBadge } from "@/components/ui";
import { fill, getDictionary, isLocale, plural } from "@/i18n/config";
import { getExtra } from "@/i18n/extra";
import { categories, POPULAR, toolBySlug, tools } from "@/lib/catalog";

export default async function Home({ params }: PageProps<"/[lang]">) {
  const { lang } = await params;
  if (!isLocale(lang)) notFound();
  const t = getDictionary(lang);
  const x = getExtra(lang);
  const b = `/${lang}`;
  const popular = POPULAR.map((s) => toolBySlug(s)!).filter(Boolean);
  const cats = Object.entries(categories).map(([key, label]) => ({ key, label: label[lang], count: tools.filter((tool) => tool.category === key).length }));
  const steps = t.home.steps;

  return (
    <>
      {/* Hero: drafting paper with control limits; the problem box is the page's one primary action. */}
      <section className="q-graph q-limits border-b border-line">
        <Container className="grid items-center gap-10 py-12 sm:py-16 lg:grid-cols-[1.08fr_1fr] lg:gap-14 lg:py-20">
          <div>
            <h1 className="max-w-[17ch] text-[clamp(2.1rem,1.3rem+3vw,3.4rem)] leading-[1.12] font-bold">{t.home.title}</h1>
            <p className="mt-5 max-w-[56ch] text-[1.0625rem] text-ink-2 sm:text-lg">{t.home.lead}</p>

            <form action={`${b}/start`} method="get" className="q-panel mt-8 p-3 sm:p-4">
              <label htmlFor="hero-problem" className="q-label px-1">
                {x.home.problemLabel}
              </label>
              <textarea
                id="hero-problem"
                name="q"
                rows={3}
                required
                minLength={3}
                maxLength={5000}
                dir="auto"
                className="q-input min-h-[104px]"
                placeholder={x.home.problemPlaceholder}
                aria-describedby="hero-problem-note"
              />
              <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
                <p id="hero-problem-note" className="q-help max-w-[34ch] px-1">
                  {x.home.problemNote}
                </p>
                <button type="submit" className="q-btn q-btn-primary q-btn-lg w-full sm:w-auto">
                  {x.home.problemSubmit}
                </button>
              </div>
            </form>

            <p className="mt-5 px-1">
              <Link href={`${b}/tools`} className="q-link inline-flex min-h-[40px] items-center gap-1.5">
                <Icon name="grid" size={18} />
                {t.home.secondary}
              </Link>
            </p>
          </div>

          <ParetoPreview locale={lang} title={t.home.sampleTitle} caseText={x.home.sampleCase} findingLabel={x.home.sampleFinding} caption={t.home.sampleCaption} />
        </Container>
      </section>

      {/* How a case works: a real four-step sequence, drawn as a run line. */}
      <section className="q-section">
        <Container>
          <h2 className="q-reveal text-[1.5rem] font-semibold sm:text-[1.75rem]">{t.home.stepsTitle}</h2>
          <ProcessSteps steps={steps.map((st) => ({ title: st.title, text: st.text }))} />
        </Container>
      </section>

      {/* Categories: the standard's own grouping, with real counts from the catalog. */}
      <section className="q-section border-y border-line bg-surface">
        <Container>
          <div className="q-reveal flex flex-wrap items-end justify-between gap-4">
            <div>
              <h2 className="text-[1.5rem] font-semibold sm:text-[1.75rem]">{x.home.categoriesTitle}</h2>
              <p className="mt-2 max-w-2xl text-ink-2">{x.home.categoriesLead}</p>
            </div>
            <Link href={`${b}/tools`} className="q-link inline-flex min-h-[40px] items-center gap-1 text-[0.9375rem]">
              {t.home.allTools}
              <Icon name="chevron" size={16} flip />
            </Link>
          </div>
          <ul className="mt-8 grid gap-px overflow-hidden rounded-q-lg border border-line bg-line sm:grid-cols-2 lg:grid-cols-4">
            {cats.map((c, i) => (
              <li key={c.key} className="q-reveal bg-surface" style={{ "--d": i % 4 } as CSSProperties}>
                <Link href={`${b}/tools?cat=${c.key}`} style={catStyle(c.key)} className="flex h-full min-h-[88px] items-center gap-4 p-5 transition-colors duration-150 hover:bg-surface-2">
                  <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-q bg-[color-mix(in_srgb,var(--q-cat)_12%,var(--q-surface))] text-[var(--q-cat)]">
                    <Icon name={c.key} size={22} />
                  </span>
                  <span className="min-w-0">
                    <span className="block font-semibold">{c.label}</span>
                    <span className="text-sm text-muted">{plural(x.home.toolCount, c.count)}</span>
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </Container>
      </section>

      {/* Frequently used tools */}
      <section className="q-section pb-6">
        <Container>
          <div className="q-reveal flex flex-wrap items-end justify-between gap-4">
            <h2 className="text-[1.5rem] font-semibold sm:text-[1.75rem]">{t.home.popular}</h2>
            <Link href={`${b}/tools`} className="q-link inline-flex min-h-[40px] items-center gap-1 text-[0.9375rem]">
              {t.home.allTools}
              <Icon name="chevron" size={16} flip />
            </Link>
          </div>
          <ul className="mt-6 grid gap-3 md:grid-cols-2">
            {popular.map((tool, i) => (
              <li key={tool.slug} className="q-reveal" style={{ "--d": i % 2 } as CSSProperties}>
                <Link href={`${b}/tools/${tool.slug}`} style={catStyle(tool.category)} className="q-card q-card-link q-cat-bar flex h-full flex-col gap-2 p-4 sm:p-5">
                  <span className="flex items-start justify-between gap-3">
                    <span className="text-[1.0625rem] font-semibold">{tool.name[lang]}</span>
                    <StatusBadge kind={tool.engine_kind} t={t} />
                  </span>
                  <span className="text-[0.9375rem] text-ink-2">{tool.when_to_use[lang]}</span>
                  <span className="mt-auto flex flex-wrap items-center gap-x-2 gap-y-1 pt-1 text-xs text-muted">
                    <CategoryDot category={tool.category} />
                    <span>{tool.category_label[lang]}</span>
                    <span aria-hidden="true" className="text-line-strong">
                      /
                    </span>
                    <span>{fill(t.tool.number, { n: tool.number })}</span>
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </Container>
      </section>
    </>
  );
}
