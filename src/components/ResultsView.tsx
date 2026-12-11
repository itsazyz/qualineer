"use client";

import { useEffect, useRef, useState } from "react";
import { pick } from "@/i18n/config";
import { api, fetchReportHtml } from "@/lib/api";
import type { Insight, ResultRecord, Table } from "@/lib/types";
import { ExportPanel } from "./ExportPanel";
import { useI18n } from "./I18nProvider";
import { PlotlyChart } from "./PlotlyChart";
import { Notice, Skeleton } from "./ui";

type Tab = "chart" | "table" | "insights" | "raw" | "report";

const SEV: Record<Insight["severity"], string> = {
  critical: "bg-danger text-white",
  warning: "bg-warn text-white",
  positive: "bg-accent text-white",
  info: "bg-info text-white",
};

function cellText(v: unknown, locale: "en" | "ar"): string {
  if (v == null) return "";
  if (typeof v === "number") return Number.isInteger(v) ? v.toLocaleString("en-US") : String(Math.round(v * 1e6) / 1e6);
  if (typeof v === "boolean") return v ? "✓" : "";
  return pick(v, locale);
}

function DataTable({ table }: { table: Table }) {
  const { locale } = useI18n();
  return (
    <div>
      <h3 className="mb-2 font-semibold">{table.title[locale]}</h3>
      <div className="max-h-[480px] overflow-auto rounded-q border border-line bg-surface">
        <table className="q-table">
          <thead>
            <tr>
              {table.columns.map((c) => (
                <th key={c.key} scope="col">
                  {c.label[locale]}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {table.rows.map((r, i) => (
              <tr key={i}>
                {table.columns.map((c) => (
                  <td key={c.key} dir="auto" className={typeof r[c.key] === "number" ? "num" : ""}>
                    {cellText(r[c.key], locale)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export function InsightList({ insights }: { insights: Insight[] }) {
  const { locale, t } = useI18n();
  return (
    <ul className="space-y-2">
      {insights.map((i) => (
        <li key={i.id} className="flex items-start gap-3 rounded-q border border-line bg-surface p-3">
          <span className={`mt-0.5 shrink-0 rounded px-2 py-0.5 text-xs font-semibold ${SEV[i.severity]}`}>{t.severity[i.severity]}</span>
          <span>{i.text[locale]}</span>
        </li>
      ))}
    </ul>
  );
}

function Report({ result }: { result: ResultRecord }) {
  const { locale, t } = useI18n();
  const [html, setHtml] = useState<string | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    let live = true;
    fetchReportHtml(result.id, locale)
      .then((h) => live && setHtml(h))
      .catch(() => live && setFailed(true));
    return () => {
      live = false;
    };
  }, [result.id, locale]);
  if (failed) return <Notice tone="danger">{t.export.failed}</Notice>;
  if (!html)
    return (
      <div role="status" className="space-y-3">
        <span className="sr-only">{t.results.reportLoading}</span>
        <Skeleton className="h-6 w-1/2" />
        <Skeleton className="h-96 w-full" />
      </div>
    );
  return <iframe title={t.results.tabs.report} srcDoc={html} sandbox="" className="h-[75vh] w-full rounded-q border border-line bg-white" />;
}

function Interpretation({ result, aiEnabled, auto = false }: { result: ResultRecord; aiEnabled: boolean; auto?: boolean }) {
  const { locale, t } = useI18n();
  const [interp, setInterp] = useState(result.interpretation);
  const [state, setState] = useState<"" | "busy" | "failed">(auto && aiEnabled && !result.interpretation ? "busy" : "");
  const autoStarted = useRef(false);
  useEffect(() => {
    if (!auto || state !== "busy" || autoStarted.current) return;
    autoStarted.current = true;
    api
      .interpret(result.id)
      .then((res) => {
        if (res.ok && res.interpretation) {
          setInterp(res.interpretation);
          setState("");
        } else setState("failed");
      })
      .catch(() => setState("failed"));
  }, [auto, state, result.id]);
  if (!interp && !aiEnabled) return null;
  return (
    <section className="rounded-q border border-info/30 bg-info-soft p-4">
      <h3 className="font-semibold">{t.results.interpretTitle}</h3>
      {interp ? (
        <div className="mt-2 space-y-2">
          <p className="font-semibold">{interp.headline[locale]}</p>
          <p className="text-ink-2">{interp.summary[locale]}</p>
          {interp.next_steps.length > 0 && (
            <>
              <p className="text-sm font-semibold">{t.results.nextSteps}</p>
              <ul className="list-disc space-y-1 ps-5 text-ink-2">
                {interp.next_steps.map((s, i) => (
                  <li key={i}>{s[locale]}</li>
                ))}
              </ul>
            </>
          )}
          <p className="text-xs text-muted">{t.results.interpretNote}</p>
        </div>
      ) : (
        <div className="mt-2">
          {state === "failed" && <p className="mb-2 text-sm text-ink-2">{t.results.interpretFailed}</p>}
          <button
            type="button"
            className="q-btn q-btn-secondary"
            disabled={state === "busy"}
            onClick={async () => {
              setState("busy");
              try {
                const res = await api.interpret(result.id);
                if (res.ok && res.interpretation) {
                  setInterp(res.interpretation);
                  setState("");
                } else setState("failed");
              } catch {
                setState("failed");
              }
            }}
          >
            {state === "busy" ? t.results.interpretWorking : t.results.interpretButton}
          </button>
        </div>
      )}
    </section>
  );
}

export function ResultsView({
  result,
  toolName,
  onFixData,
  aiEnabled = false,
  autoInterpret = false,
}: {
  result: ResultRecord;
  toolName: string;
  onFixData?: () => void;
  aiEnabled?: boolean;
  autoInterpret?: boolean;
}) {
  const { locale, t, f } = useI18n();
  const [tab, setTab] = useState<Tab>(autoInterpret && aiEnabled ? "insights" : "chart");
  const out = result.output;
  const font = locale === "ar" ? "IBM Plex Sans Arabic, IBM Plex Sans, sans-serif" : "IBM Plex Sans, IBM Plex Sans Arabic, sans-serif";
  const created = new Date(result.created_at).toLocaleString(locale === "ar" ? "ar-EG-u-nu-latn" : "en-GB", { dateStyle: "medium", timeStyle: "short" });

  if (out.status === "failed_validation") {
    return (
      <div className="space-y-4">
        <Notice tone="danger" title={t.results.failedTitle}>
          {t.results.failedLead}
        </Notice>
        <ul className="q-card divide-y divide-line">
          {out.errors.map((e, i) => (
            <li key={i} className="flex flex-wrap gap-x-3 px-4 py-3 text-sm">
              {e.row != null && <span className="num font-semibold">{f(t.execute.row, { n: e.row })}</span>}
              <span>{pick(e.message, locale)}</span>
            </li>
          ))}
        </ul>
        {onFixData && (
          <button type="button" className="q-btn q-btn-primary" onClick={onFixData}>
            {t.results.fixData}
          </button>
        )}
        <ExportPanel result={result} />
      </div>
    );
  }

  if (out.status === "guidance_only") {
    return (
      <div className="space-y-4">
        <h2 className="text-lg font-semibold">{t.results.guidanceTitle}</h2>
        <ol className="q-card space-y-3 p-5">
          {out.guidance?.steps[locale].map((s, i) => (
            <li key={i} className="flex gap-3">
              <span className="num inline-flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-accent-soft text-xs font-semibold text-accent-strong">{i + 1}</span>
              {s}
            </li>
          ))}
        </ol>
        <ExportPanel result={result} />
      </div>
    );
  }

  const tabs: Tab[] = ["chart", "table", "insights", "raw", "report"];
  return (
    <div className="space-y-6">
      <section aria-labelledby="key-results">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h2 id="key-results" className="text-lg font-semibold">
            {t.results.keyResults} · {toolName}
          </h2>
          <span className="text-xs text-muted">{f(t.results.created, { date: created })}</span>
        </div>
        <dl className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-4">
          {out.metrics.slice(0, 12).map((m) => (
            <div key={m.key} className="q-card p-3">
              <dt className="text-xs text-muted">{m.label[locale]}</dt>
              <dd className={`mt-1 text-lg font-semibold ${typeof m.value === "number" ? "num" : ""}`} dir="auto">
                {pick(m.display, locale)}
              </dd>
            </div>
          ))}
        </dl>
      </section>

      {out.warnings.length > 0 && (
        <div className="space-y-2">
          {out.warnings.map((w, i) => (
            <Notice key={i} tone="warning">
              {pick(w.message, locale)}
            </Notice>
          ))}
        </div>
      )}

      <section>
        <div role="tablist" aria-label={t.results.title} className="flex overflow-x-auto border-b border-line">
          {tabs.map((k) => (
            <button
              key={k}
              role="tab"
              type="button"
              aria-selected={tab === k}
              aria-controls={`result-${k}`}
              id={`result-tab-${k}`}
              className={`shrink-0 border-b-2 px-4 py-3 text-sm font-semibold ${tab === k ? "border-accent text-accent-strong" : "border-transparent text-ink-2 hover:text-ink"}`}
              onClick={() => setTab(k)}
            >
              {t.results.tabs[k]}
            </button>
          ))}
        </div>
        <div id={`result-${tab}`} role="tabpanel" aria-labelledby={`result-tab-${tab}`} className="pt-5">
          {tab === "chart" &&
            (out.charts.length ? (
              <div className="space-y-6">
                {out.charts.map((c) => (
                  <figure key={c.key} className="q-card p-3 sm:p-4">
                    <figcaption className="mb-2 font-semibold">{c.title[locale]}</figcaption>
                    <PlotlyChart figure={c.figures[locale]} label={c.title[locale]} fontFamily={font} />
                  </figure>
                ))}
              </div>
            ) : (
              <p className="text-muted">{t.results.noCharts}</p>
            ))}
          {tab === "table" && (
            <div className="space-y-6">
              {out.tables.map((tb) => (
                <DataTable key={tb.key} table={tb} />
              ))}
            </div>
          )}
          {tab === "insights" && (
            <div className="space-y-5">
              <InsightList insights={out.insights} />
              <Interpretation result={result} aiEnabled={aiEnabled} auto={autoInterpret} />
            </div>
          )}
          {tab === "raw" && (
            <div className="space-y-5 text-sm">
              <div className="q-card p-4">
                <h3 className="font-semibold">{t.results.rawInput}</h3>
                {result.input_raw ? (
                  <p className="num mt-1 text-ink-2">
                    {t.results.file}: {result.input_raw.filename} · {result.input_raw.size.toLocaleString("en-US")} B · {result.input_raw.format}
                    {result.input_raw.encoding ? ` · ${result.input_raw.encoding}` : ""}
                  </p>
                ) : (
                  <p className="mt-1 text-ink-2">{t.results.noFile}</p>
                )}
              </div>
              {(result.input_parsed.rows?.length ?? 0) > 0 && (
                <DataTable
                  table={{
                    key: "input",
                    title: { en: t.results.rawParsed, ar: t.results.rawParsed },
                    columns: Object.keys(result.input_parsed.rows![0]).map((k) => ({ key: k, label: { en: k, ar: k } })),
                    rows: result.input_parsed.rows!.slice(0, 300),
                  }}
                />
              )}
              <details className="q-card p-4">
                <summary className="cursor-pointer font-semibold">{t.results.rawOutput}</summary>
                <pre className="mt-3 max-h-96 overflow-auto rounded-q bg-surface-2 p-3 text-xs" dir="ltr">
                  {JSON.stringify({ ...out, charts: out.charts.map((c) => ({ key: c.key, title: c.title })) }, null, 2)}
                </pre>
              </details>
              <p className="num text-xs break-all text-muted" dir="ltr">
                {t.results.checksum}: {result.checksum} · {t.results.engine}: {result.engine_version}
              </p>
            </div>
          )}
          {tab === "report" && <Report result={result} />}
        </div>
      </section>

      <ExportPanel result={result} />
    </div>
  );
}
