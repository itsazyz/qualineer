"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { pick, type L10n } from "@/i18n/config";
import { api, ApiError } from "@/lib/api";
import { loadTool, store, useAiEnabled } from "@/lib/hooks";
import type { CaseRecord, CaseSummary, ResultRecord, ToolRecord } from "@/lib/types";
import { errorText, useI18n } from "./I18nProvider";
import { ResultsView } from "./ResultsView";
import { Container, Icon, Notice, PageSkeleton, Skeleton } from "./ui";

function useDate() {
  const { locale } = useI18n();
  return (iso: string) => new Date(iso).toLocaleString(locale === "ar" ? "ar-EG-u-nu-latn" : "en-GB", { dateStyle: "medium", timeStyle: "short" });
}

export function CasesList({ names }: { names: Record<string, L10n> }) {
  const { locale, t, f } = useI18n();
  const fmt = useDate();
  const [items, setItems] = useState<CaseSummary[] | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const load = useCallback(() => {
    setError("");
    setItems(null);
    api
      .listCases()
      .then((r) => setItems(r.items))
      .catch((e: ApiError) => setError(e.code === "network" ? t.cases.loadError : errorText(t, e.code)));
  }, [t]);
  useEffect(() => {
    api
      .listCases()
      .then((r) => setItems(r.items))
      .catch((e: ApiError) => setError(e.code === "network" ? t.cases.loadError : errorText(t, e.code)));
  }, [t]);

  async function remove(id: string) {
    if (!window.confirm(t.cases.deleteConfirm)) return;
    try {
      await api.deleteCase(id);
      store.remove(`qualineer:wizard:${id}`);
      setItems((xs) => (xs ?? []).filter((c) => c.id !== id));
      setNotice(t.cases.deleted);
    } catch (e) {
      setError(errorText(t, (e as ApiError).code));
    }
  }

  return (
    <Container className="py-10">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-[1.75rem] font-semibold sm:text-[2rem]">{t.cases.title}</h1>
          <p className="mt-2 max-w-2xl text-sm text-muted">{t.cases.lead}</p>
        </div>
        <Link href={`/${locale}/start`} className="q-btn q-btn-primary">
          <Icon name="plus" size={18} />
          {t.nav.start}
        </Link>
      </div>
      <div className="mt-6 space-y-3" aria-live="polite">
        {notice && <Notice tone="success">{notice}</Notice>}
        {error && (
          <Notice tone="danger">
            {error}{" "}
            <button type="button" className="font-semibold underline" onClick={load}>
              {t.cases.retry}
            </button>
          </Notice>
        )}
        {!items && !error && (
          <div className="space-y-3" role="status">
            <span className="sr-only">{t.common.loading}</span>
            {[0, 1, 2].map((i) => (
              <Skeleton key={i} className="h-20 w-full" />
            ))}
          </div>
        )}
        {items && items.length === 0 && (
          <div className="q-card px-6 py-12 text-center">
            <Icon name="folder" size={30} className="mx-auto text-muted" />
            <p className="mt-3 text-lg font-semibold">{t.cases.empty}</p>
            <p className="mt-1 text-sm text-muted">{t.cases.emptyLead}</p>
            <div className="mt-6 flex flex-wrap items-center justify-center gap-4">
              <Link href={`/${locale}/start`} className="q-btn q-btn-primary">
                <Icon name="plus" size={18} />
                {t.nav.start}
              </Link>
              <Link href={`/${locale}/tools`} className="q-link">
                {t.home.secondary}
              </Link>
            </div>
          </div>
        )}
        {items && items.length > 0 && (
          <ul className="divide-y divide-line rounded-q-lg border border-line bg-surface">
            {items.map((c) => (
              <li key={c.id} className="flex flex-col gap-2 p-4 sm:flex-row sm:items-center sm:gap-4">
                <div className="min-w-0 flex-1">
                  <Link href={`/${locale}/cases/${c.id}`} className="font-semibold hover:text-accent-strong" dir="auto">
                    {c.title}
                  </Link>
                  <p className="mt-0.5 text-xs text-muted">
                    {f(t.cases.updated, { date: fmt(c.updated_at) })} · {f(t.cases.results, { n: c.result_count })}
                    {c.selected_tool_slug ? ` · ${pick(names[c.selected_tool_slug], locale)}` : ""}
                  </p>
                </div>
                <div className="flex gap-2">
                  <Link href={`/${locale}/start?case=${c.id}&step=${c.result_count ? 4 : c.selected_tool_slug ? 3 : 2}`} className="q-btn q-btn-secondary min-h-[40px] text-sm">
                    {t.cases.continue}
                  </Link>
                  <button type="button" className="q-btn q-btn-ghost min-h-[40px] text-sm text-danger" onClick={() => remove(c.id)}>
                    {t.cases.delete}
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>
    </Container>
  );
}

export function CaseDetail({ names }: { names: Record<string, L10n> }) {
  const { locale, t } = useI18n();
  const fmt = useDate();
  const { id } = useParams<{ id: string }>();
  const [c, setC] = useState<CaseRecord | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    api
      .getCase(id)
      .then(setC)
      .catch((e: ApiError) => setError(errorText(t, e.code)));
  }, [id, t]);
  if (error)
    return (
      <Container className="py-10">
        <Notice tone="danger">{error}</Notice>
      </Container>
    );
  if (!c)
    return (
      <Container className="py-10">
        <PageSkeleton />
      </Container>
    );
  return (
    <Container className="py-10">
      <Link href={`/${locale}/cases`} className="text-sm text-accent-strong hover:underline">
        {t.cases.title}
      </Link>
      <div className="mt-3 flex flex-wrap items-start justify-between gap-4">
        <h1 className="text-[1.75rem] font-semibold sm:text-[2rem]" dir="auto">
          {c.title}
        </h1>
        <Link href={`/${locale}/start?case=${c.id}&step=${c.results.length ? 4 : c.selected_tool_slug ? 3 : 2}`} className="q-btn q-btn-primary">
          {t.cases.continue}
        </Link>
      </div>
      <section className="q-card mt-6 p-5">
        <h2 className="text-sm font-semibold text-muted">{t.cases.problem}</h2>
        <p className="mt-1 whitespace-pre-line" dir="auto">
          {c.problem_description}
        </p>
        {c.recommendation && (
          <>
            <h2 className="mt-5 text-sm font-semibold text-muted">{t.cases.recommended}</h2>
            <ul className="mt-2 flex flex-wrap gap-2">
              {[c.recommendation.top, ...c.recommendation.alternatives].map((r) => (
                <li key={r.slug}>
                  <Link
                    href={`/${locale}/tools/${r.slug}`}
                    className={`inline-block rounded-full border px-3 py-1 text-sm ${r.slug === c.selected_tool_slug ? "border-accent bg-accent-soft font-semibold text-accent-strong" : "border-line-strong"}`}
                  >
                    {r.name[locale]}
                  </Link>
                </li>
              ))}
            </ul>
          </>
        )}
      </section>
      <section className="mt-8">
        <h2 className="text-lg font-semibold">{t.cases.resultsTitle}</h2>
        {c.results.length === 0 ? (
          <p className="mt-2 text-muted">{t.cases.noResults}</p>
        ) : (
          <ul className="mt-3 divide-y divide-line rounded-q-lg border border-line bg-surface">
            {c.results.map((r) => (
              <li key={r.id}>
                <Link href={`/${locale}/results/${r.id}`} className="flex flex-col gap-1 p-4 hover:bg-surface-2 sm:flex-row sm:items-center sm:gap-4">
                  <span className="font-semibold sm:w-56">{pick(names[r.tool_slug], locale)}</span>
                  <span className="flex-1 text-sm text-ink-2">{r.headline ? pick(r.headline, locale) : ""}</span>
                  <span className="text-xs text-muted">{fmt(r.created_at)}</span>
                  <span className={`text-xs font-semibold ${r.status === "success" ? "text-accent-strong" : r.status === "failed_validation" ? "text-danger" : "text-muted"}`}>
                    {r.status === "success" ? t.severity.positive : r.status === "failed_validation" ? t.results.failedTitle : t.status.guidance}
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </section>
    </Container>
  );
}

export function ResultPage() {
  const { locale, t } = useI18n();
  const aiEnabled = useAiEnabled();
  const { id } = useParams<{ id: string }>();
  const [r, setR] = useState<ResultRecord | null>(null);
  const [tool, setTool] = useState<ToolRecord | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    api
      .getResult(id)
      .then((res) => {
        setR(res);
        return loadTool(res.tool_slug).then(setTool);
      })
      .catch((e: ApiError) => setError(errorText(t, e.code)));
  }, [id, t]);
  return (
    <Container className="py-10">
      {error && <Notice tone="danger">{error}</Notice>}
      {!error && !r && <PageSkeleton />}
      {r && (
        <>
          {r.case_id && (
            <Link href={`/${locale}/cases/${r.case_id}`} className="text-sm text-accent-strong hover:underline">
              {t.results.openCase}
            </Link>
          )}
          <h1 className="mt-2 mb-6 text-[1.75rem] font-semibold sm:text-[2rem]">{tool?.name[locale] ?? r.tool_slug}</h1>
          <ResultsView result={r} toolName={tool?.name[locale] ?? r.tool_slug} aiEnabled={aiEnabled} />
        </>
      )}
    </Container>
  );
}
