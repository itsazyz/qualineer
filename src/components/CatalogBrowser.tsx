"use client";

import Link from "next/link";
import { useEffect, useMemo, useState, useSyncExternalStore } from "react";
import type { L10n } from "@/i18n/config";
import { getExtra } from "@/i18n/extra";
import type { ToolSummary } from "@/lib/types";
import { useI18n } from "./I18nProvider";
import { catStyle, CategoryDot, Icon, StatusBadge } from "./ui";

const norm = (s: string) =>
  s
    .toLowerCase()
    .replace(/[ً-ْـ]/g, "")
    .replace(/[أإآ]/g, "ا")
    .replace(/ى/g, "ي")
    .replace(/ة/g, "ه");

const noopSubscribe = () => () => {};

/**
 * The tool register: tools grouped under their ISO 10009 category, one row per tool showing what it does and what
 * you enter to run it. Search, status and category filters work together; the category is kept in the address.
 */
export function CatalogBrowser({ tools, categories, needs }: { tools: ToolSummary[]; categories: Record<string, L10n>; needs: Record<string, L10n[]> }) {
  const { locale, t, f } = useI18n();
  const x = getExtra(locale);
  const [q, setQ] = useState("");
  const [picked, setCat] = useState<string | null>(null);
  const [onlyWorking, setOnlyWorking] = useState(false);

  // A category can be linked to (/tools?cat=statistical). The page is static, so the address is read on the client;
  // once the visitor picks a chip, their choice wins and the address follows it (shareable filters).
  const urlCat = useSyncExternalStore(
    noopSubscribe,
    () => new URLSearchParams(window.location.search).get("cat") ?? "",
    () => "",
  );
  const cat = picked ?? (Object.prototype.hasOwnProperty.call(categories, urlCat) ? urlCat : "");
  useEffect(() => {
    if (picked === null) return;
    const url = new URL(window.location.href);
    if (cat) url.searchParams.set("cat", cat);
    else url.searchParams.delete("cat");
    if (url.href !== window.location.href) window.history.replaceState(null, "", url);
  }, [cat, picked]);

  const counts = useMemo(() => {
    const c: Record<string, number> = {};
    for (const tool of tools) if (!onlyWorking || tool.status === "working") c[tool.category] = (c[tool.category] ?? 0) + 1;
    return c;
  }, [tools, onlyWorking]);

  const shown = useMemo(() => {
    const nq = norm(q.trim());
    return tools.filter(
      (tool) =>
        (!cat || tool.category === cat) &&
        (!onlyWorking || tool.status === "working") &&
        (!nq || norm(`${tool.name.en} ${tool.name.ar} ${tool.description.en} ${tool.description.ar} ${tool.slug}`).includes(nq)),
    );
  }, [tools, q, cat, onlyWorking]);

  const groups = useMemo(
    () => Object.keys(categories).map((key) => ({ key, items: shown.filter((tool) => tool.category === key) })).filter((g) => g.items.length > 0),
    [categories, shown],
  );
  const total = onlyWorking ? tools.filter((tool) => tool.status === "working").length : tools.length;
  const b = `/${locale}`;
  const sep = locale === "ar" ? "، " : ", ";
  const clear = () => {
    setQ("");
    setCat("");
    setOnlyWorking(false);
  };

  return (
    <div>
      <div role="search" aria-label={x.catalog.filters} className="-mx-4 border-b border-line bg-bg/95 px-4 py-3 sm:-mx-6 sm:px-6 lg:sticky lg:top-16 lg:z-10 lg:backdrop-blur-sm">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
          <div className="relative flex-1">
            <label htmlFor="tool-search" className="sr-only">
              {t.catalog.search}
            </label>
            <Icon name="search" size={18} className="pointer-events-none absolute start-3 top-1/2 -translate-y-1/2 text-muted" />
            <input
              id="tool-search"
              type="search"
              className="q-input ps-10"
              value={q}
              placeholder={t.catalog.searchPlaceholder}
              onChange={(e) => setQ(e.target.value)}
              autoComplete="off"
            />
          </div>
          <div role="group" aria-label={t.catalog.status} className="inline-flex shrink-0 rounded-q border border-line-strong bg-surface p-1">
            {[
              [false, t.catalog.statusAll],
              [true, t.catalog.statusWorking],
            ].map(([val, label]) => (
              <button
                key={String(val)}
                type="button"
                aria-pressed={onlyWorking === val}
                onClick={() => setOnlyWorking(val as boolean)}
                className={`min-h-[36px] flex-1 rounded-[6px] px-3 text-sm font-semibold whitespace-nowrap transition-colors duration-150 ${
                  onlyWorking === val ? "bg-ink text-bg" : "text-ink-2 hover:bg-surface-2"
                }`}
              >
                {label as string}
              </button>
            ))}
          </div>
        </div>
        <div role="group" aria-label={t.catalog.category} className="mt-3 flex flex-wrap gap-2">
          <button type="button" className="q-chip" aria-pressed={cat === ""} onClick={() => setCat("")}>
            {x.catalog.allShort}
            <span className="q-chip-count num">{total}</span>
          </button>
          {Object.entries(categories).map(([k, v]) => (
            <button key={k} type="button" className="q-chip" aria-pressed={cat === k} onClick={() => setCat(cat === k ? "" : k)}>
              <CategoryDot category={k} />
              {v[locale]}
              <span className="q-chip-count num">{counts[k] ?? 0}</span>
            </button>
          ))}
        </div>
      </div>

      <p className="mt-5 text-sm text-muted" aria-live="polite">
        {f(t.catalog.count, { n: shown.length })}
      </p>

      {shown.length === 0 ? (
        <div className="q-card mt-3 p-10 text-center">
          <Icon name="search" size={28} className="mx-auto text-muted" />
          <p className="mt-3 text-ink-2">{t.catalog.empty}</p>
          <button type="button" className="q-btn q-btn-secondary mt-5" onClick={clear}>
            {t.catalog.clear}
          </button>
        </div>
      ) : (
        <div className="mt-3 space-y-8">
          {groups.map((g) => (
            <section key={g.key} aria-labelledby={`cat-${g.key}`} style={catStyle(g.key)} className="scroll-mt-40">
              <h2 id={`cat-${g.key}`} className="q-reveal flex items-center gap-3 pb-3">
                <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-q bg-[color-mix(in_srgb,var(--q-cat)_14%,var(--q-surface))] text-[var(--q-cat)]">
                  <Icon name={g.key} size={20} />
                </span>
                <span className="text-lg font-semibold">{categories[g.key][locale]}</span>
                <span className="num text-sm text-muted">{g.items.length}</span>
              </h2>
              <ul className="q-reveal overflow-hidden rounded-q-lg border border-line bg-surface">
                {g.items.map((tool) => {
                  const inputs = needs[tool.slug] ?? [];
                  return (
                    <li key={tool.slug} className="border-b border-line last:border-b-0">
                      <Link
                        href={`${b}/tools/${tool.slug}`}
                        className="group relative grid gap-x-5 gap-y-1.5 px-4 py-4 transition-colors duration-150 hover:bg-surface-2 sm:px-5 md:grid-cols-[2.25rem_minmax(0,1fr)_minmax(0,15rem)_auto] md:items-center"
                      >
                        <span aria-hidden="true" className="absolute inset-y-0 start-0 w-[3px] bg-[var(--q-cat)] opacity-0 transition-opacity duration-150 group-hover:opacity-100" />
                        <span className="num hidden text-sm text-muted md:block">{String(tool.number).padStart(2, "0")}</span>
                        <span className="min-w-0">
                          <span className="flex items-baseline gap-2">
                            <span className="num text-xs text-muted md:hidden">{String(tool.number).padStart(2, "0")}</span>
                            <span className="text-[1.0625rem] leading-snug font-semibold group-hover:text-accent-strong">{tool.name[locale]}</span>
                          </span>
                          <span className="mt-0.5 line-clamp-2 block text-sm text-ink-2">{tool.description[locale]}</span>
                        </span>
                        <span className="min-w-0 text-sm">
                          <span className="text-muted">{x.catalog.needs}: </span>
                          <span className="text-ink-2">{inputs.length ? inputs.map((l) => l[locale]).join(sep) : x.catalog.noInput}</span>
                        </span>
                        <span className="flex items-center justify-between gap-3 md:justify-end">
                          <StatusBadge kind={tool.engine_kind} t={t} />
                          <Icon name="chevron" size={18} flip className="text-muted transition-transform duration-150 group-hover:translate-x-0.5 rtl:group-hover:-translate-x-0.5" />
                        </span>
                      </Link>
                    </li>
                  );
                })}
              </ul>
            </section>
          ))}
        </div>
      )}
    </div>
  );
}
