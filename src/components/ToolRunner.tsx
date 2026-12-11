"use client";

import { useEffect, useRef, useState } from "react";
import { pick } from "@/i18n/config";
import { getExtra } from "@/i18n/extra";
import { api, ApiError, fileToBase64, textToBase64, type SourcePayload } from "@/lib/api";
import { useAiEnabled } from "@/lib/hooks";
import type { EngineError, FieldSpec, ParseResponse, PrepareResponse, ResultRecord, ToolRecord, TransformPlan, ValidateResponse } from "@/lib/types";
import { errorText, useI18n } from "./I18nProvider";
import { Icon, Notice, Skeleton } from "./ui";

export type DataMode = "upload" | "paste" | "manual" | "example";

export interface DataState {
  mode: DataMode;
  rows: Record<string, string>[];
  params: Record<string, string>;
  upload: { filename: string; content_b64: string; size: number } | null;
  paste: string;
  mapping: Record<string, number | null> | null;
  hasHeader: boolean | null;
  sheet?: string | null;
  parsed: ParseResponse | null;
  validated: ValidateResponse | null;
  validatedKey: string | null;
  /** AI preparation of the uploaded file; when `transform` is set the run uses it instead of `mapping`. */
  ai?: PrepareResponse | null;
  transform?: TransformPlan | null;
  aiNote?: string;
}

export const emptyData = (tool?: ToolRecord | null): DataState => ({
  mode: "upload",
  rows: [],
  params: Object.fromEntries((tool?.inputs_schema.params ?? []).filter((p) => p.default != null).map((p) => [p.key, String(p.default)])),
  upload: null,
  paste: "",
  mapping: null,
  hasHeader: null,
  sheet: null,
  parsed: null,
  validated: null,
  validatedKey: null,
  ai: null,
  transform: null,
  aiNote: "",
});

const MAX_UPLOAD_MB = 3; // base64 inside JSON must stay under the 4.5 MB request limit

function toStr(v: unknown): string {
  if (v == null) return "";
  return String(v);
}

export function sourceOf(data: DataState): SourcePayload {
  if ((data.mode === "upload" || data.mode === "paste") && data.upload) {
    const upload = { filename: data.upload.filename, content_b64: data.upload.content_b64 };
    if (data.transform) return { kind: "upload", upload, transform: data.transform, has_header: data.hasHeader, sheet: data.sheet ?? null };
    return { kind: "upload", upload, mapping: data.mapping ?? undefined, has_header: data.hasHeader, sheet: data.sheet ?? null };
  }
  return { kind: "manual", rows: data.rows.filter((r) => Object.values(r).some((v) => v.trim() !== "")) };
}

export const dataKey = (data: DataState) => JSON.stringify([sourceOf(data), data.params]);

/**
 * Asks the AI to read the uploaded file and prepare it for this tool. Returns the state changes to apply:
 * the reading itself, the plan (used for runs) and any settings it found in the file or the description.
 */
export async function aiPrepare(tool: ToolRecord, data: DataState, description?: string | null): Promise<Partial<DataState>> {
  if (!data.upload) return {};
  let res: PrepareResponse;
  try {
    res = await api.prepare(tool.slug, { filename: data.upload.filename, content_b64: data.upload.content_b64 }, {
      has_header: data.hasHeader,
      description: description ?? null,
      note: data.aiNote || null,
    });
  } catch (e) {
    res = { ok: false, code: (e as ApiError).code ?? "network", errors: [] };
  }
  if (!res.ok || !res.plan) return { ai: res, transform: null, validated: null, validatedKey: null };
  return {
    ai: res,
    transform: res.plan,
    sheet: res.sheet ?? data.sheet ?? null,
    params: { ...data.params, ...(res.params ?? {}) },
    validated: null,
    validatedKey: null,
  };
}

export function hasData(data: DataState): boolean {
  const s = sourceOf(data);
  return s.kind === "upload" || (s.rows?.length ?? 0) > 0;
}

function ErrorList({ errors, tool }: { errors: EngineError[]; tool: ToolRecord }) {
  const { locale, t, f } = useI18n();
  const labels = Object.fromEntries([...tool.inputs_schema.columns, ...tool.inputs_schema.params].map((c) => [c.key, c.label[locale]]));
  return (
    <div className="rounded-q border border-danger/30 bg-danger-soft p-4" role="alert">
      <p className="font-semibold text-danger">{f(t.execute.problems, { n: errors.length })}</p>
      <ul className="mt-2 space-y-1 text-sm">
        {errors.slice(0, 30).map((e, i) => (
          <li key={i} className="flex flex-wrap gap-x-2">
            {e.row != null && <span className="num font-semibold">{f(t.execute.row, { n: e.row })}</span>}
            {e.column && <span className="text-muted">{labels[e.column] ?? e.column}</span>}
            <span>{pick(e.message, locale)}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function FieldInput({ field, value, onChange, id, compact }: { field: FieldSpec; value: string; onChange: (v: string) => void; id: string; compact?: boolean }) {
  const { locale } = useI18n();
  const cls = `q-input ${compact ? "min-h-[38px] py-1 text-sm" : ""}`;
  if (field.type === "select") {
    return (
      <select id={id} className={cls} value={value} onChange={(e) => onChange(e.target.value)} aria-label={compact ? field.label[locale] : undefined}>
        <option value="">—</option>
        {field.options?.map((o) => (
          <option key={o.value} value={o.value}>
            {o.label[locale]}
          </option>
        ))}
      </select>
    );
  }
  if (field.type === "text" && !compact) {
    return <textarea id={id} className={`${cls} min-h-[80px]`} value={value} onChange={(e) => onChange(e.target.value)} />;
  }
  const numeric = field.type === "number" || field.type === "integer";
  return (
    <input
      id={id}
      className={cls}
      value={value}
      inputMode={numeric ? "decimal" : undefined}
      dir={numeric ? "ltr" : undefined}
      aria-label={compact ? field.label[locale] : undefined}
      onChange={(e) => onChange(e.target.value)}
    />
  );
}

export function ToolRunner({
  tool,
  data,
  setData,
  caseId,
  onResult,
  description,
}: {
  tool: ToolRecord;
  data: DataState;
  setData: (updater: (d: DataState) => DataState) => void;
  caseId?: string | null;
  onResult: (r: ResultRecord) => void;
  /** The case's problem description, so the AI can read the file with the user's goal in mind. */
  description?: string | null;
}) {
  const { locale, t, f } = useI18n();
  const aiEnabled = useAiEnabled();
  const [busy, setBusy] = useState<"" | "parse" | "check" | "run">("");
  const [aiBusy, setAiBusy] = useState(false);
  const aiTicket = useRef(0);
  const [error, setError] = useState("");
  const [dragging, setDragging] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);
  const schema = tool.inputs_schema;
  const cols = schema.columns;

  // Reads a file that arrived without an AI reading (attached at the case intake, or restored from an earlier visit).
  const autoRead = useRef<string | null>(null);
  useEffect(() => {
    const content = data.upload?.content_b64;
    if (tool.status !== "working" || !aiEnabled || !content || !data.parsed?.ok || data.ai || aiBusy || busy !== "" || autoRead.current === content) return;
    if (data.mode !== "upload" && data.mode !== "paste") return;
    autoRead.current = content;
    void runAi(data);
    // runAi reads the latest data through its argument; re-running on every keystroke is not wanted
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [aiEnabled, data.upload?.content_b64, data.parsed?.ok, data.ai, data.mode]);

  if (tool.status === "guidance_only") {
    return (
      <div className="space-y-5">
        <Notice tone="info" title={t.execute.guidanceTitle}>
          {t.execute.guidanceLead}
        </Notice>
        <ol className="q-card space-y-3 p-5">
          {tool.guidance[locale].map((s, i) => (
            <li key={i} className="flex gap-3">
              <span className="num inline-flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-accent-soft text-xs font-semibold text-accent-strong">{i + 1}</span>
              <span>{s}</span>
            </li>
          ))}
        </ol>
        {error && <Notice tone="danger">{error}</Notice>}
        <button
          type="button"
          className="q-btn q-btn-primary"
          disabled={busy !== ""}
          onClick={async () => {
            setBusy("run");
            setError("");
            try {
              onResult(await api.run(tool.slug, { kind: "manual", rows: [] }, {}, caseId));
            } catch (e) {
              setError(errorText(t, (e as ApiError).code));
            } finally {
              setBusy("");
            }
          }}
        >
          {t.execute.guidanceDone}
        </button>
      </div>
    );
  }

  const update = (patch: Partial<DataState>) => setData((d) => ({ ...d, ...patch }));

  /** Runs the AI reading for the given state; the result is ignored if the file changed or the user skipped. */
  async function runAi(base: DataState) {
    if (!base.upload) return;
    const ticket = ++aiTicket.current;
    setAiBusy(true);
    let goal = description;
    if (goal == null && caseId) goal = await api.getCase(caseId).then((c) => c.problem_description).catch(() => null);
    const patch = await aiPrepare(tool, base, goal);
    if (ticket !== aiTicket.current) return;
    setAiBusy(false);
    setData((d) => (d.upload?.content_b64 === base.upload?.content_b64 ? { ...d, ...patch } : d));
  }

  function skipAi() {
    aiTicket.current++;
    setAiBusy(false);
  }

  async function parseUpload(upload: { filename: string; content_b64: string; size: number }, hasHeader: boolean | null, mode: DataMode, sheet: string | null = null, withAi = false) {
    setBusy("parse");
    setError("");
    try {
      const res = await api.parse(tool.slug, { filename: upload.filename, content_b64: upload.content_b64 }, hasHeader, sheet);
      const patch: Partial<DataState> = {
        mode,
        upload,
        parsed: res,
        mapping: res.ok ? res.mapping ?? null : null,
        hasHeader: res.ok ? res.table!.has_header : hasHeader,
        sheet: res.ok ? res.table!.sheet ?? null : sheet,
        validated: null,
        validatedKey: null,
        ...(withAi ? { ai: null, transform: null } : { transform: null }),
      };
      setData((d) => ({ ...d, ...patch }));
      if (withAi && res.ok && aiEnabled) runAi({ ...data, ...patch } as DataState);
    } catch (e) {
      setError(errorText(t, (e as ApiError).code));
    } finally {
      setBusy("");
    }
  }

  async function onFile(file: File | undefined) {
    if (!file) return;
    if (file.size > MAX_UPLOAD_MB * 1024 * 1024) {
      setError(t.errors.tooLarge);
      return;
    }
    const content_b64 = await fileToBase64(file);
    await parseUpload({ filename: file.name, content_b64, size: file.size }, null, "upload", null, true);
  }

  async function check(): Promise<boolean> {
    setBusy("check");
    setError("");
    try {
      const res = await api.validate(tool.slug, sourceOf(data), data.params);
      setData((d) => ({ ...d, validated: res, validatedKey: dataKey(d) }));
      return res.ok;
    } catch (e) {
      setError(errorText(t, (e as ApiError).code));
      return false;
    } finally {
      setBusy("");
    }
  }

  async function run() {
    if (!hasData(data) && cols.length > 0) {
      setError(t.execute.noData);
      return;
    }
    setError("");
    setBusy("run");
    try {
      const result = await api.run(tool.slug, sourceOf(data), data.params, caseId);
      onResult(result);
    } catch (e) {
      setError(errorText(t, (e as ApiError).code));
    } finally {
      setBusy("");
    }
  }

  const loadExample = () => {
    const rows = schema.example.rows.map((r) => Object.fromEntries(cols.map((c) => [c.key, toStr(r[c.key])])));
    const params = { ...data.params, ...Object.fromEntries(Object.entries(schema.example.params).map(([k, v]) => [k, toStr(v)])) };
    update({ mode: "manual", rows, params, validated: null, validatedKey: null });
  };

  const table = data.parsed?.ok ? data.parsed.table! : null;
  const stale = data.validated && data.validatedKey !== dataKey(data);
  const tabs: DataMode[] = cols.length ? ["upload", "paste", "manual", "example"] : [];
  const manualRows = data.rows.length ? data.rows : [Object.fromEntries(cols.map((c) => [c.key, ""]))];

  return (
    <div className="space-y-6">
      {cols.length > 0 && (
        <section className="q-card overflow-hidden">
          <div role="tablist" aria-label={t.execute.title} className="flex overflow-x-auto border-b border-line">
            {tabs.map((m) => (
              <button
                key={m}
                role="tab"
                type="button"
                id={`tab-${m}`}
                aria-selected={data.mode === m}
                aria-controls={`panel-${m}`}
                className={`shrink-0 border-b-2 px-4 py-3 text-sm font-semibold ${data.mode === m ? "border-accent text-accent-strong" : "border-transparent text-ink-2 hover:text-ink"}`}
                onClick={() => update({ mode: m })}
              >
                {t.execute.tabs[m]}
              </button>
            ))}
          </div>
          <div id={`panel-${data.mode}`} role="tabpanel" aria-labelledby={`tab-${data.mode}`} className="space-y-4 p-4 sm:p-5">
            {data.mode === "upload" && (
              <div
                className={`rounded-q border-2 border-dashed p-6 text-center ${dragging ? "border-accent bg-accent-soft" : "border-line-strong"}`}
                onDragOver={(e) => {
                  e.preventDefault();
                  setDragging(true);
                }}
                onDragLeave={() => setDragging(false)}
                onDrop={(e) => {
                  e.preventDefault();
                  setDragging(false);
                  onFile(e.dataTransfer.files?.[0]);
                }}
              >
                <input ref={fileRef} type="file" accept=".csv,.tsv,.txt,.xlsx,.json" className="sr-only" id="file-input" onChange={(e) => onFile(e.target.files?.[0])} />
                <label htmlFor="file-input" className="q-btn q-btn-secondary cursor-pointer">
                  {data.upload ? t.execute.uploadReplace : t.execute.uploadButton}
                </label>
                <p className="mt-2 text-sm text-muted">{t.execute.uploadDrop}</p>
                <p className="mt-1 text-xs text-muted">{f(t.execute.uploadHint, { mb: MAX_UPLOAD_MB })}</p>
              </div>
            )}
            {data.mode === "paste" && (
              <div className="space-y-3">
                <label htmlFor="paste" className="q-label">
                  {t.execute.pasteHint}
                </label>
                <textarea
                  id="paste"
                  className="q-input min-h-[160px] font-mono text-sm"
                  dir="auto"
                  value={data.paste}
                  placeholder={t.execute.pastePlaceholder}
                  onChange={(e) => update({ paste: e.target.value })}
                />
                <button
                  type="button"
                  className="q-btn q-btn-secondary"
                  disabled={!data.paste.trim() || busy !== ""}
                  onClick={() => {
                    const content_b64 = textToBase64(data.paste);
                    parseUpload({ filename: "pasted.txt", content_b64, size: data.paste.length }, null, "paste", null, true);
                  }}
                >
                  {t.execute.pasteRead}
                </button>
              </div>
            )}
            {data.mode === "manual" && (
              <div className="space-y-3">
                <div className="overflow-x-auto rounded-q border border-line">
                  <table className="q-table">
                    <thead>
                      <tr>
                        <th scope="col" className="w-10">
                          #
                        </th>
                        {cols.map((c) => (
                          <th key={c.key} scope="col" className="min-w-[140px]">
                            {c.label[locale]}
                            {!c.required && <span className="ms-1 text-xs font-normal text-muted">({t.execute.optional})</span>}
                          </th>
                        ))}
                        <th scope="col" className="w-10" />
                      </tr>
                    </thead>
                    <tbody>
                      {manualRows.map((row, i) => (
                        <tr key={i}>
                          <td className="num text-muted">{i + 1}</td>
                          {cols.map((c) => (
                            <td key={c.key} className="p-1">
                              <FieldInput
                                compact
                                id={`r${i}-${c.key}`}
                                field={c}
                                value={row[c.key] ?? ""}
                                onChange={(v) =>
                                  setData((d) => {
                                    const rows = d.rows.length ? [...d.rows] : [Object.fromEntries(cols.map((cc) => [cc.key, ""]))];
                                    rows[i] = { ...rows[i], [c.key]: v };
                                    return { ...d, rows };
                                  })
                                }
                              />
                            </td>
                          ))}
                          <td className="p-1">
                            <button
                              type="button"
                              className="q-btn q-btn-ghost min-h-[38px] px-2 text-danger"
                              aria-label={f(t.execute.manualRemoveRow, { n: i + 1 })}
                              onClick={() => setData((d) => ({ ...d, rows: d.rows.filter((_, j) => j !== i) }))}
                            >
                              ×
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    className="q-btn q-btn-secondary"
                    onClick={() => setData((d) => ({ ...d, rows: [...(d.rows.length ? d.rows : manualRows), Object.fromEntries(cols.map((c) => [c.key, ""]))] }))}
                  >
                    {t.execute.manualAddRow}
                  </button>
                  {data.rows.length > 0 && (
                    <button type="button" className="q-btn q-btn-ghost" onClick={() => update({ rows: [] })}>
                      {t.execute.manualClear}
                    </button>
                  )}
                </div>
              </div>
            )}
            {data.mode === "example" && (
              <div className="space-y-3">
                <p className="text-ink-2">{t.execute.exampleLead}</p>
                <button type="button" className="q-btn q-btn-secondary" onClick={loadExample}>
                  {t.execute.exampleLoad}
                </button>
              </div>
            )}
            <div className="flex flex-wrap items-center gap-x-3 gap-y-1 border-t border-line pt-3 text-sm">
              <span className="text-muted">{t.execute.templates}</span>
              <a className="font-semibold text-accent-strong hover:underline" href={`/api/tools/${tool.slug}/template?format=csv&lang=${locale}`} download>
                {t.execute.templateCsv}
              </a>
              <a className="font-semibold text-accent-strong hover:underline" href={`/api/tools/${tool.slug}/template?format=xlsx&lang=${locale}`} download>
                {t.execute.templateXlsx}
              </a>
              <span className="text-muted">·</span>
              <span className="text-muted">
                {t.execute.columns}: {cols.map((c) => `${c.label[locale]}${c.required ? "" : ` (${t.execute.optional})`}`).join(locale === "ar" ? "، " : ", ")}
              </span>
            </div>
          </div>
        </section>
      )}

      {data.mode === "manual" && data.rows.length > 0 && !data.validated && schema.example.rows.length > 0 && JSON.stringify(data.rows[0]) === JSON.stringify(Object.fromEntries(cols.map((c) => [c.key, toStr(schema.example.rows[0][c.key])]))) && (
        <Notice tone="success">{t.execute.exampleLoaded}</Notice>
      )}

      {(data.mode === "upload" || data.mode === "paste") && data.parsed && !data.parsed.ok && <ErrorList errors={data.parsed.errors} tool={tool} />}

      {(data.mode === "upload" || data.mode === "paste") && table && data.upload && aiEnabled && (
        <AiPanel
          tool={tool}
          data={data}
          busy={aiBusy}
          onSkip={skipAi}
          onRead={() => runAi(data)}
          onNote={(aiNote) => update({ aiNote })}
          onManual={() => update({ transform: null, validated: null, validatedKey: null })}
          onUseAi={() => data.ai?.plan && update({ transform: data.ai.plan, validated: null, validatedKey: null })}
        />
      )}

      {(data.mode === "upload" || data.mode === "paste") && table && data.upload && !data.transform && !aiBusy && (
        <section className="q-card space-y-4 p-4 sm:p-5">
          <div>
            <h3 className="font-semibold">{t.execute.mappingTitle}</h3>
            <p className="text-sm text-muted">{t.execute.mappingLead}</p>
            <p className="num mt-1 text-xs text-muted">
              {f(t.execute.fileSummary, { name: data.upload.filename, rows: table.row_count, cols: table.column_count })}
            </p>
          </div>
          {(table.sheets?.filter((s) => s.kind !== "empty").length ?? 0) > 1 && (
            <div>
              <label htmlFor="sheet-pick" className="q-label">
                {t.execute.sheet}
              </label>
              <select
                id="sheet-pick"
                className="q-input"
                value={data.sheet ?? table.sheet ?? ""}
                onChange={(e) => parseUpload(data.upload!, null, data.mode, e.target.value)}
              >
                {table.sheets!
                  .filter((s) => s.kind !== "empty")
                  .map((s) => (
                    <option key={s.name} value={s.name}>
                      {s.name} — {t.execute.sheetKinds[s.kind]} · {f(t.execute.sheetSize, { rows: s.rows, cols: s.columns })}
                    </option>
                  ))}
              </select>
              <p className="q-help mt-1">{t.execute.sheetHelp}</p>
            </div>
          )}
          {table.warnings.map((w) => (
            <Notice key={w.code} tone={w.code === "sheet_used" ? "info" : "warning"}>
              {pick(w.message, locale)}
            </Notice>
          ))}
          {(data.parsed?.column_errors?.length ?? 0) > 0 && !data.validated && <ErrorList errors={data.parsed!.column_errors!} tool={tool} />}
          {(table.notes?.length ?? 0) > 0 && (
            <details className="rounded-q border border-line bg-surface-2 px-3 py-2 text-sm">
              <summary className="cursor-pointer font-semibold">{t.execute.notesTitle}</summary>
              <ul className="mt-2 space-y-1 text-ink-2" dir="auto">
                {table.notes!.slice(0, 30).map((n, i) => (
                  <li key={i}>{n}</li>
                ))}
              </ul>
            </details>
          )}
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              className="h-4 w-4 accent-[var(--q-accent)]"
              checked={!!data.hasHeader}
              onChange={(e) => parseUpload(data.upload!, e.target.checked, data.mode, data.sheet ?? null)}
            />
            {t.execute.hasHeader}
          </label>
          <div className="grid gap-3 sm:grid-cols-2">
            {cols.map((c) => (
              <div key={c.key}>
                <label htmlFor={`map-${c.key}`} className="q-label">
                  {c.label[locale]} {c.required ? "" : <span className="font-normal text-muted">({t.execute.optional})</span>}
                </label>
                <select
                  id={`map-${c.key}`}
                  className="q-input"
                  value={data.mapping?.[c.key] ?? ""}
                  onChange={(e) => update({ mapping: { ...(data.mapping ?? {}), [c.key]: e.target.value === "" ? null : Number(e.target.value) } })}
                >
                  <option value="">{t.execute.mappingNone}</option>
                  {table.headers.map((h, i) => (
                    <option key={i} value={i}>
                      {h}
                    </option>
                  ))}
                </select>
              </div>
            ))}
          </div>
          <details>
            <summary className="cursor-pointer text-sm font-semibold text-accent-strong">{t.execute.previewTitle}</summary>
            <div className="mt-2 max-h-72 overflow-auto rounded-q border border-line">
              <table className="q-table">
                <thead>
                  <tr>
                    {table.headers.map((h, i) => (
                      <th key={i} scope="col">
                        {h}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {table.rows.slice(0, 15).map((r, i) => (
                    <tr key={i}>
                      {r.map((c, j) => (
                        <td key={j} dir="auto">
                          {c}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </details>
        </section>
      )}

      {schema.params.length > 0 && (
        <section className="q-card space-y-4 p-4 sm:p-5">
          <h3 className="font-semibold">{t.execute.params}</h3>
          <div className="grid gap-4 sm:grid-cols-2">
            {schema.params.map((p) => (
              <div key={p.key} className={p.type === "text" ? "sm:col-span-2" : ""}>
                <label htmlFor={`param-${p.key}`} className="q-label">
                  {p.label[locale]} {p.required && p.default == null && <span className="text-danger">*</span>}
                </label>
                <FieldInput id={`param-${p.key}`} field={p} value={data.params[p.key] ?? ""} onChange={(v) => update({ params: { ...data.params, [p.key]: v } })} />
                {p.help && <p className="q-help mt-1">{p.help[locale]}</p>}
              </div>
            ))}
          </div>
        </section>
      )}

      {data.validated && (
        <section className="space-y-3" aria-live="polite">
          {stale && <Notice tone="warning">{t.execute.changed}</Notice>}
          {data.validated.errors.length > 0 ? (
            <ErrorList errors={data.validated.errors} tool={tool} />
          ) : (
            <div className="q-card p-4 sm:p-5">
              <h3 className="font-semibold">{t.execute.understoodTitle}</h3>
              <p className="text-sm text-muted">
                {f(t.execute.understoodRows, { n: data.validated.row_count })} {data.validated.row_count > 50 && f(t.execute.showingFirst, { n: 50 })}
              </p>
              <div className="mt-3 max-h-80 overflow-auto rounded-q border border-line">
                <table className="q-table">
                  <thead>
                    <tr>
                      <th scope="col">#</th>
                      {cols.map((c) => (
                        <th key={c.key} scope="col">
                          {c.label[locale]}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {data.validated.rows.slice(0, 50).map((r, i) => (
                      <tr key={i}>
                        <td className="num text-muted">{toStr(r._row)}</td>
                        {cols.map((c) => {
                          const v = r[c.key];
                          const opt = c.options?.find((o) => o.value === v);
                          return (
                            <td key={c.key} dir="auto" className={typeof v === "number" ? "num" : ""}>
                              {opt ? opt.label[locale] : toStr(v)}
                            </td>
                          );
                        })}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </section>
      )}

      {error && <Notice tone="danger">{error}</Notice>}

      <div className="flex flex-wrap items-center gap-3">
        <button type="button" className="q-btn q-btn-secondary" disabled={busy !== "" || aiBusy || (cols.length > 0 && !hasData(data))} onClick={check}>
          {busy === "check" ? t.execute.checking : t.execute.check}
        </button>
        <button type="button" className="q-btn q-btn-primary px-6" disabled={busy !== "" || aiBusy || (cols.length > 0 && !hasData(data))} onClick={run}>
          {busy === "run" ? t.execute.running : t.execute.run}
        </button>
        {busy === "parse" && <span className="text-sm text-muted">{t.common.loading}</span>}
      </div>
    </div>
  );
}

/** The AI's reading of the uploaded file: what it found, what it did to the data, and the rows it prepared. */
function AiPanel({
  tool,
  data,
  busy,
  onSkip,
  onRead,
  onNote,
  onManual,
  onUseAi,
}: {
  tool: ToolRecord;
  data: DataState;
  busy: boolean;
  onSkip: () => void;
  onRead: () => void;
  onNote: (note: string) => void;
  onManual: () => void;
  onUseAi: () => void;
}) {
  const { locale, t, f } = useI18n();
  const extra = getExtra(locale);
  const x = extra.ai;
  const ai = data.ai ?? null;

  if (busy) {
    return (
      <section className="q-card q-ai-card p-4 sm:p-5" aria-live="polite" aria-busy="true">
        <div className="flex items-center gap-3">
          <span className="q-ai-pulse" aria-hidden="true" />
          <h3 className="font-semibold">{x.busy}</h3>
        </div>
        <p className="mt-1 max-w-[62ch] text-sm text-ink-2">{x.busyLead}</p>
        <div className="mt-4 space-y-2">
          <Skeleton className="h-3 w-2/3" />
          <Skeleton className="h-3 w-1/2" />
          <Skeleton className="h-20 w-full" />
        </div>
        <button type="button" className="q-btn q-btn-ghost q-btn-sm mt-3" onClick={onSkip}>
          {x.skip}
        </button>
      </section>
    );
  }

  const refine = (
    <form
      className="flex flex-col gap-2 sm:flex-row sm:items-end"
      onSubmit={(e) => {
        e.preventDefault();
        onRead();
      }}
    >
      <div className="flex-1">
        <label htmlFor="ai-note" className="q-label">
          {x.refineLabel}
        </label>
        <input id="ai-note" className="q-input" dir="auto" maxLength={500} value={data.aiNote ?? ""} placeholder={x.refinePlaceholder} onChange={(e) => onNote(e.target.value)} />
      </div>
      <button type="submit" className="q-btn q-btn-secondary">
        <Icon name="spark" size={18} />
        {x.reread}
      </button>
    </form>
  );

  if (!ai) {
    return (
      <section className="q-card q-ai-card flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between sm:p-5">
        <p className="max-w-[62ch] text-sm text-ink-2">{x.readLead}</p>
        <button type="button" className="q-btn q-btn-secondary shrink-0" onClick={onRead}>
          <Icon name="spark" size={18} />
          {x.readButton}
        </button>
      </section>
    );
  }

  if (!ai.ok || !ai.plan) {
    return (
      <section className="q-card space-y-3 p-4 sm:p-5">
        <Notice tone="warning" title={ai.code === "not_ready" ? x.notReady : x.failed}>
          {ai.code === "rate_limited" && <p>{t.errors.rateLimited}</p>}
          {ai.errors.length > 0 && (
            <ul className="mt-1 list-disc space-y-0.5 ps-5">
              {ai.errors.slice(0, 5).map((e, i) => (
                <li key={i}>{pick(e.message, locale)}</li>
              ))}
            </ul>
          )}
        </Notice>
        {refine}
      </section>
    );
  }

  if (!data.transform) {
    return (
      <section className="q-card flex flex-wrap items-center justify-between gap-3 p-4">
        <p className="text-sm text-ink-2">{x.manualOn}</p>
        <button type="button" className="q-btn q-btn-ghost q-btn-sm" onClick={onUseAi}>
          <Icon name="spark" size={18} />
          {x.useAi}
        </button>
      </section>
    );
  }

  const rows = ai.rows ?? [];
  const cols = tool.inputs_schema.columns.filter((c) => rows.some((r) => (r[c.key] ?? "") !== ""));
  const paramLabels = Object.fromEntries(tool.inputs_schema.params.map((p) => [p.key, p.label[locale]]));
  const params = Object.entries(ai.params ?? {});
  const conf = ai.confidence ?? "medium";
  const confTone = conf === "high" ? "bg-accent-soft text-accent-strong" : conf === "medium" ? "bg-warn-soft text-warn" : "bg-danger-soft text-danger";

  return (
    <section className="q-card q-ai-card overflow-hidden" aria-live="polite">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line px-4 py-3 sm:px-5">
        <h3 className="flex items-center gap-2 font-semibold">
          <Icon name="spark" size={18} className="text-accent" />
          {x.title}
        </h3>
        <div className="flex flex-wrap items-center gap-2">
          <span className={`q-tag ${confTone}`}>{x.confidence[conf]}</span>
          <span className="q-tag">{extra.recommend.aiTag}</span>
        </div>
      </div>
      <div className="space-y-5 p-4 sm:p-5">
        {ai.file_summary?.[locale] && (
          <div>
            <p className="text-sm font-semibold text-muted">{x.summary}</p>
            <p className="mt-1 max-w-[70ch]">{ai.file_summary[locale]}</p>
          </div>
        )}
        {(ai.steps?.length ?? 0) > 0 && (
          <div>
            <p className="text-sm font-semibold text-muted">{x.steps}</p>
            <ol className="mt-2 space-y-2">
              {ai.steps!.map((s, i) => (
                <li key={i} className="flex gap-3 text-[0.9375rem]">
                  <span className="mt-0.5 inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-accent-soft text-[0.7rem] font-bold text-accent-strong tabular-nums">
                    {i + 1}
                  </span>
                  <span>{s[locale]}</span>
                </li>
              ))}
            </ol>
          </div>
        )}
        {(ai.warnings?.length ?? 0) > 0 && (
          <Notice tone="warning">
            <ul className="list-disc space-y-0.5 ps-5">
              {ai.warnings!.map((w, i) => (
                <li key={i}>{w[locale]}</li>
              ))}
            </ul>
          </Notice>
        )}
        {params.length > 0 && (
          <p className="text-sm">
            <span className="font-semibold">{x.params}: </span>
            {params.map(([k, v]) => `${paramLabels[k] ?? k} = ${v}`).join(locale === "ar" ? "، " : ", ")}
          </p>
        )}
        {rows.length > 0 && (
          <div>
            <p className="flex flex-wrap items-baseline gap-x-2 text-sm">
              <span className="font-semibold text-accent-strong">{f(x.ready, { n: ai.row_count ?? rows.length })}</span>
              {ai.source_rows != null && <span className="text-muted">{f(x.fromRows, { n: ai.source_rows })}</span>}
            </p>
            <p className="sr-only">{x.preview}</p>
            <div className="mt-2 max-h-64 overflow-auto rounded-q border border-line">
              <table className="q-table">
                <thead>
                  <tr>
                    {cols.map((c) => (
                      <th key={c.key} scope="col">
                        {c.label[locale]}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {rows.slice(0, 8).map((r, i) => (
                    <tr key={i}>
                      {cols.map((c) => (
                        <td key={c.key} dir="auto">
                          {r[c.key]}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
        {refine}
        <button type="button" className="q-btn q-btn-ghost q-btn-sm -ms-2" onClick={onManual}>
          {x.manual}
        </button>
      </div>
    </section>
  );
}
