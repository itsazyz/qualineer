"use client";

import Link from "next/link";
import { useState } from "react";
import { api, ApiError } from "@/lib/api";
import { store, useAiEnabled, useHydrated } from "@/lib/hooks";
import type { CaseRecord, ResultRecord, ToolRecord } from "@/lib/types";
import { errorText, useI18n } from "./I18nProvider";
import { ResultsView } from "./ResultsView";
import { emptyData, ToolRunner, type DataState } from "./ToolRunner";
import { Icon, Notice, PageSkeleton } from "./ui";

/** "I know my tool" path: run a tool directly, then optionally save the result into a case. */
export function RunTool({ tool }: { tool: ToolRecord }) {
  const hydrated = useHydrated();
  return hydrated ? <RunToolInner tool={tool} /> : <PageSkeleton />;
}

function RunToolInner({ tool }: { tool: ToolRecord }) {
  const { locale, t } = useI18n();
  const aiEnabled = useAiEnabled();
  const key = `qualineer:run:${tool.slug}`;
  const [data, setDataState] = useState<DataState>(() => store.get<DataState>(key) ?? emptyData(tool));
  const [result, setResult] = useState<ResultRecord | null>(null);
  const [view, setView] = useState<"data" | "result">("data");
  const [title, setTitle] = useState("");
  const [savedCase, setSavedCase] = useState<CaseRecord | null>(null);
  const [error, setError] = useState("");

  const setData = (fn: (d: DataState) => DataState) =>
    setDataState((d) => {
      const next = fn(d);
      store.set(key, next.upload && next.upload.content_b64.length > 1_500_000 ? { ...next, upload: null, parsed: null } : next);
      return next;
    });

  async function save() {
    if (!result) return;
    setError("");
    try {
      setSavedCase(await api.attach(result.id, { title: title || null, problem_description: title || null, language: locale }));
    } catch (e) {
      setError(errorText(t, (e as ApiError).code));
    }
  }

  if (view === "result" && result) {
    return (
      <div className="space-y-6">
        <ResultsView result={result} toolName={tool.name[locale]} onFixData={() => setView("data")} aiEnabled={aiEnabled} />
        <section className="q-card p-4 sm:p-5">
          {savedCase ? (
            <p className="flex flex-wrap items-center gap-3">
              <span className="inline-flex items-center gap-1.5 font-semibold text-accent-strong">
                <Icon name="check" size={18} />
                {t.results.savedCase}
              </span>
              <Link href={`/${locale}/cases/${savedCase.id}`} className="font-semibold text-accent-strong hover:underline">
                {t.results.openCase}
              </Link>
            </p>
          ) : (
            <form
              className="flex flex-wrap items-end gap-3"
              onSubmit={(e) => {
                e.preventDefault();
                save();
              }}
            >
              <div className="min-w-[220px] flex-1">
                <label htmlFor="case-title" className="q-label">
                  {t.results.saveTitle}
                </label>
                <input id="case-title" className="q-input" dir="auto" value={title} placeholder={tool.name[locale]} onChange={(e) => setTitle(e.target.value)} />
              </div>
              <button type="submit" className="q-btn q-btn-secondary">
                {t.results.saveCase}
              </button>
            </form>
          )}
          {error && (
            <div className="mt-3">
              <Notice tone="danger">{error}</Notice>
            </div>
          )}
        </section>
        <button type="button" className="q-btn q-btn-ghost" onClick={() => setView("data")}>
          {t.results.runAgain}
        </button>
      </div>
    );
  }

  return (
    <ToolRunner
      tool={tool}
      data={data}
      setData={setData}
      onResult={(r) => {
        setResult(r);
        setSavedCase(null);
        setView("result");
        window.scrollTo({ top: 0 });
      }}
    />
  );
}
