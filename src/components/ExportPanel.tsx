"use client";

import { useState } from "react";
import type { Locale } from "@/i18n/config";
import { downloadExport, type ApiError } from "@/lib/api";
import type { ResultRecord } from "@/lib/types";
import { errorText, useI18n } from "./I18nProvider";
import { Notice } from "./ui";

const GROUPS = {
  chart: ["chart_png", "chart_svg", "chart_pdf"],
  data: ["data_csv", "data_xlsx", "data_tsv", "data_json"],
  report: ["report_pdf", "report_docx", "report_html", "report_md"],
  insights: ["insights_txt", "insights_md"],
} as const;

export function ExportPanel({ result }: { result: ResultRecord }) {
  const { locale, t, f } = useI18n();
  const enabled = result.status === "success";
  const hasCharts = result.output.charts.length > 0;
  const [selected, setSelected] = useState<string[]>(["report_pdf", "data_xlsx"]);
  const [lang, setLang] = useState<Locale>(locale);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ tone: "success" | "danger"; text: string } | null>(null);

  const toggle = (k: string) => setSelected((s) => (s.includes(k) ? s.filter((x) => x !== k) : [...s, k]));

  async function go(formats: string[] | "all") {
    setBusy(true);
    setMessage(null);
    try {
      const name = await downloadExport(result.id, formats, lang);
      setMessage({ tone: "success", text: f(t.export.done, { name }) });
    } catch (e) {
      setMessage({ tone: "danger", text: (e as ApiError).code === "network" ? errorText(t, "network") : t.export.failed });
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="q-card p-4 sm:p-5" aria-labelledby="export-title">
      <h2 id="export-title" className="text-lg font-semibold">
        {t.export.title}
      </h2>
      {!enabled ? (
        <p className="mt-2 text-sm text-muted">{t.export.disabled}</p>
      ) : (
        <>
          <p className="mt-1 text-sm text-muted">{t.export.lead}</p>
          <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {(Object.keys(GROUPS) as (keyof typeof GROUPS)[]).map((g) => (
              <fieldset key={g} disabled={g === "chart" && !hasCharts}>
                <legend className="mb-2 text-sm font-semibold">{t.export.groups[g]}</legend>
                <div className="space-y-1.5">
                  {GROUPS[g].map((k) => (
                    <label key={k} className="flex items-center gap-2 text-sm">
                      <input type="checkbox" className="h-4 w-4 accent-[var(--q-accent)]" checked={selected.includes(k)} onChange={() => toggle(k)} />
                      {t.export.formats[k]}
                    </label>
                  ))}
                </div>
              </fieldset>
            ))}
          </div>
          <div className="mt-5 flex flex-wrap items-end gap-3 border-t border-line pt-4">
            <div>
              <label htmlFor="export-lang" className="q-label">
                {t.export.language}
              </label>
              <select id="export-lang" className="q-input min-h-[44px] w-auto" value={lang} onChange={(e) => setLang(e.target.value as Locale)}>
                <option value="en">English</option>
                <option value="ar">العربية</option>
              </select>
            </div>
            <button type="button" className="q-btn q-btn-secondary" disabled={busy || selected.length === 0} onClick={() => go(selected)}>
              {busy ? t.export.working : f(t.export.selected, { n: selected.length })}
            </button>
            <button type="button" className="q-btn q-btn-ghost" disabled={busy} onClick={() => go("all")}>
              {t.export.all}
            </button>
          </div>
          {message && (
            <div className="mt-3" aria-live="polite">
              <Notice tone={message.tone}>{message.text}</Notice>
            </div>
          )}
        </>
      )}
    </section>
  );
}
