import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { catStyle, CategoryDot, Container, Icon, StatusBadge } from "@/components/ui";
import { EXPLAINERS } from "@/data/explainers";
import { fill, getDictionary, isLocale, locales, type Locale } from "@/i18n/config";
import { getExtra } from "@/i18n/extra";
import { toolBySlug, tools } from "@/lib/catalog";
import { pageMeta } from "@/lib/seo";

export function generateStaticParams() {
  return locales.flatMap((lang) => tools.map((t) => ({ lang, slug: t.slug })));
}

export async function generateMetadata({ params }: PageProps<"/[lang]/tools/[slug]">): Promise<Metadata> {
  const { lang, slug } = await params;
  const tool = toolBySlug(slug);
  if (!isLocale(lang) || !tool) return {};
  return pageMeta(lang, `/tools/${slug}`, tool.name[lang], tool.description[lang]);
}

export default async function ToolPage({ params }: PageProps<"/[lang]/tools/[slug]">) {
  const { lang, slug } = await params;
  const tool = toolBySlug(slug);
  if (!isLocale(lang) || !tool) notFound();
  const t = getDictionary(lang);
  const b = `/${lang}`;
  const related = tools.filter((x) => x.category === tool.category && x.slug !== tool.slug).slice(0, 6);
  const schema = tool.inputs_schema;
  const x = getExtra(lang);
  const ex = EXPLAINERS[tool.slug];
  return (
    <>
      <div className="border-b border-line bg-surface" style={catStyle(tool.category)}>
        <Container className="py-8 sm:py-10">
          <nav aria-label="Breadcrumb" className="mb-5 text-sm">
            <ol className="flex flex-wrap items-center gap-1.5 text-muted">
              <li>
                <Link href={`${b}/tools`} className="q-link font-medium">
                  {t.tool.back}
                </Link>
              </li>
              <li aria-hidden="true">
                <Icon name="chevron" size={14} flip />
              </li>
              <li>
                <Link href={`${b}/tools?cat=${tool.category}`} className="q-link font-medium">
                  {tool.category_label[lang]}
                </Link>
              </li>
            </ol>
          </nav>
          <p className="q-eyebrow">{fill(t.tool.number, { n: tool.number })}</p>
          <h1 className="mt-1.5 text-[1.875rem] font-semibold sm:text-[2.375rem]">{tool.name[lang]}</h1>
          <div className="mt-3 flex flex-wrap items-center gap-3">
            <StatusBadge kind={tool.engine_kind} t={t} />
            <span className="inline-flex items-center gap-1.5 text-sm text-ink-2">
              <CategoryDot category={tool.category} />
              {tool.category_label[lang]}
            </span>
          </div>
          <p className="mt-5 max-w-[62ch] text-[1.0625rem] text-ink-2 sm:text-lg">{tool.description[lang]}</p>
        </Container>
      </div>

      <Container className="py-10">
        <div className="grid gap-10 lg:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)] lg:gap-12">
          <article className="min-w-0">
            <section aria-labelledby="explain-title">
              <h2 id="explain-title" className="text-xl font-semibold">
                {x.explain.heading}
              </h2>
              <dl className="mt-4 grid gap-3 sm:grid-cols-2">
                {ex && (
                  <ExplainCard icon="help" title={x.explain.what} className="sm:col-span-2" d={0}>
                    <p className="text-[1.0625rem] text-ink">{ex.what[lang]}</p>
                  </ExplainCard>
                )}
                <ExplainCard icon="search" title={x.explain.when} d={1}>
                  <p>{tool.when_to_use[lang]}</p>
                </ExplainCard>
                <ExplainCard icon="upload" title={x.explain.needs} d={2}>
                  <p>{tool.data_requirements[lang]}</p>
                  {schema.columns.length > 0 && <p className="mt-2 text-sm text-muted">{x.explain.columnsNote}</p>}
                </ExplainCard>
                {ex && (
                  <ExplainCard icon="file" title={x.explain.gives} className="sm:col-span-2" d={3}>
                    <p>{ex.gives[lang]}</p>
                  </ExplainCard>
                )}
              </dl>
              {tool.slug === "flowchart" && <FlowShapes lang={lang} />}
              {ex && (
                <figure className="q-reveal q-cat-bar mt-3 rounded-q-lg bg-surface-2 px-5 py-4" style={catStyle(tool.category)}>
                  <figcaption className="flex items-center gap-2 text-sm font-semibold text-ink">
                    <Icon name="spark" size={16} className="text-[var(--q-cat)]" />
                    {x.explain.example}
                  </figcaption>
                  <p className="mt-1.5 text-ink-2">{ex.example[lang]}</p>
                </figure>
              )}
            </section>

            <section className="mt-10">
              <h2 className="text-xl font-semibold">{t.tool.how}</h2>
              <ol className="mt-4 space-y-0">
                {tool.guidance[lang].map((step, i, all) => (
                  <li key={i} className="relative flex gap-4 pb-5 last:pb-0">
                    {i < all.length - 1 && <span aria-hidden="true" className="absolute start-[13px] top-8 bottom-1 w-0.5 bg-line" />}
                    <span className="num relative z-[1] inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-full border-2 border-accent bg-surface text-xs font-bold text-accent-strong">
                      {i + 1}
                    </span>
                    <span className="pt-0.5 text-ink-2">{step}</span>
                  </li>
                ))}
              </ol>
            </section>

            {schema.columns.length > 0 && (
              <section className="mt-10">
                <h2 className="text-xl font-semibold">{t.tool.inputs}</h2>
                <div className="mt-4 overflow-x-auto rounded-q-lg border border-line bg-surface">
                  <table className="q-table">
                    <thead>
                      <tr>
                        <th scope="col">{t.tool.column}</th>
                        <th scope="col">{t.tool.type}</th>
                        <th scope="col">
                          <span className="sr-only">{t.execute.required}</span>
                        </th>
                      </tr>
                    </thead>
                    <tbody>
                      {schema.columns.map((c) => (
                        <tr key={c.key}>
                          <td className="font-medium">{c.label[lang]}</td>
                          <td className="text-ink-2">{t.tool.types[c.type]}</td>
                          <td>
                            <span className={c.required ? "q-tag bg-accent-soft text-accent-strong" : "q-tag"}>{c.required ? t.execute.required : t.execute.optional}</span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            )}
            {schema.params.length > 0 && (
              <section className="mt-10">
                <h2 className="text-xl font-semibold">{t.tool.settings}</h2>
                <ul className="mt-3 flex flex-wrap gap-2">
                  {schema.params.map((p) => (
                    <li key={p.key} className="q-tag">
                      {p.label[lang]}
                    </li>
                  ))}
                </ul>
              </section>
            )}
          </article>

          <aside className="space-y-4 lg:sticky lg:top-24 lg:self-start">
            <div className="q-panel p-5 sm:p-6">
              <h2 className="text-lg font-semibold">{tool.name[lang]}</h2>
              <p className="mt-2 text-[0.9375rem] text-ink-2">{tool.description[lang]}</p>
              {tool.accepted_formats.length > 0 && (
                <div className="mt-4">
                  <p className="text-sm text-muted">{t.tool.formats}</p>
                  <ul className="mt-2 flex flex-wrap gap-1.5">
                    {tool.accepted_formats.map((fmt) => (
                      <li key={fmt} className="q-tag num">
                        {fmt.toUpperCase()}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
              <Link href={`${b}/tools/${tool.slug}/run`} className="q-btn q-btn-primary q-btn-lg mt-6 w-full">
                <Icon name="play" size={18} />
                {tool.status === "working" ? t.tool.run : t.tool.runGuidance}
              </Link>
            </div>
            {related.length > 0 && (
              <nav aria-label={fill(t.tool.related, { category: tool.category_label[lang] })} className="q-card p-5">
                <h2 className="font-semibold">{fill(t.tool.related, { category: tool.category_label[lang] })}</h2>
                <ul className="mt-2 divide-y divide-line text-[0.9375rem]">
                  {related.map((r) => (
                    <li key={r.slug}>
                      <Link href={`${b}/tools/${r.slug}`} className="flex min-h-[44px] items-center justify-between gap-3 py-2 text-ink-2 hover:text-accent-strong">
                        <span>{r.name[lang]}</span>
                        <Icon name="chevron" size={16} flip className="text-muted" />
                      </Link>
                    </li>
                  ))}
                </ul>
              </nav>
            )}
          </aside>
        </div>
      </Container>
    </>
  );
}

function ExplainCard({ icon, title, children, className = "", d }: { icon: string; title: string; children: React.ReactNode; className?: string; d: number }) {
  return (
    <div className={`q-card q-reveal p-5 ${className}`} style={{ "--d": d } as React.CSSProperties}>
      <dt className="flex items-center gap-2 font-semibold">
        <span className="inline-flex h-7 w-7 items-center justify-center rounded-q bg-accent-soft text-accent-strong">
          <Icon name={icon} size={16} />
        </span>
        {title}
      </dt>
      <dd className="mt-2 text-[0.9375rem] text-ink-2">{children}</dd>
    </div>
  );
}

/** The flowchart's four box types, drawn the way the result chart draws them. */
function FlowShapes({ lang }: { lang: Locale }) {
  const x = getExtra(lang).explain;
  const shapes = [
    { key: "start", cls: "rounded-full border-accent bg-accent-soft font-semibold" },
    { key: "process", cls: "rounded-[4px] border-line-strong bg-surface" },
    { key: "decision", cls: "rounded-[4px] border-signal bg-warn-soft" },
    { key: "end", cls: "rounded-full border-accent bg-accent-soft font-semibold" },
  ] as const;
  return (
    <div className="q-reveal mt-3 q-card p-5">
      <p className="font-semibold">{x.shapesTitle}</p>
      <ul className="mt-3 grid gap-3 sm:grid-cols-2">
        {shapes.map((sh) => {
          const [name, text] = x.shapes[sh.key];
          return (
            <li key={sh.key} className="flex items-start gap-3">
              <span className={`inline-flex min-w-[84px] shrink-0 items-center justify-center border-2 px-2 py-1 text-sm ${sh.cls}`}>
                {sh.key === "decision" ? `◆ ${name}` : name}
              </span>
              <span className="text-sm text-ink-2">{text}</span>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
