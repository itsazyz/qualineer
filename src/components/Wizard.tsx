"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { pick } from "@/i18n/config";
import { getExtra } from "@/i18n/extra";
import { api, ApiError, fileToBase64, textToBase64 } from "@/lib/api";
import { loadTool, store, useAiEnabled, useHydrated } from "@/lib/hooks";
import type { AIUnderstanding, CaseRecord, ClassifyResult, DataProfile, ResultRecord, ToolRecord, ToolSummary } from "@/lib/types";
import { FileFormatsHelp } from "./FileFormatsHelp";
import { errorText, useI18n } from "./I18nProvider";
import { ResultsView } from "./ResultsView";
import { Stepper } from "./Stepper";
import { dataKey, emptyData, sourceOf, ToolRunner, type DataState } from "./ToolRunner";
import { Container, Icon, Notice, PageSkeleton, StatusBadge } from "./ui";

interface Intake {
  description: string;
  title: string;
  process: string;
  product: string;
  goal: string;
  data_type: string;
  urgency: string;
  useAi: boolean;
  toolSlug: string;
  upload: { filename: string; content_b64: string; size: number } | null;
  profile: DataProfile | null;
}

interface Saved {
  intake: Intake;
  selectedSlug: string | null;
  dataBySlug: Record<string, DataState>;
  resultId: string | null;
  reached: number;
}

const blankIntake: Intake = {
  description: "",
  title: "",
  process: "",
  product: "",
  goal: "",
  data_type: "",
  urgency: "",
  useAi: true,
  toolSlug: "",
  upload: null,
  profile: null,
};
type DescriptionData = NonNullable<ClassifyResult["description_data"]>;
const DESCRIPTION_FILE = "description.csv";
function descriptionUpload(csv: string) {
  const content_b64 = textToBase64(csv);
  return { filename: DESCRIPTION_FILE, content_b64, size: new TextEncoder().encode(csv).length };
}
const keyFor = (caseId: string | null) => `qualineer:wizard:${caseId ?? "draft"}`;
const MAX_PERSISTED_UPLOAD = 1_500_000;

function persistable(s: Saved): Saved {
  const dataBySlug = Object.fromEntries(
    Object.entries(s.dataBySlug).map(([k, d]) => [
      k,
      d.upload && d.upload.content_b64.length > MAX_PERSISTED_UPLOAD ? { ...d, upload: null, parsed: null, mapping: null, validated: null } : d,
    ]),
  );
  const intake = s.intake.upload && s.intake.upload.content_b64.length > MAX_PERSISTED_UPLOAD ? { ...s.intake, upload: null } : s.intake;
  return { ...s, intake, dataBySlug };
}

const blankSaved = (): Saved => ({ intake: blankIntake, selectedSlug: null, dataBySlug: {}, resultId: null, reached: 1 });

export function Wizard() {
  const hydrated = useHydrated();
  if (!hydrated) {
    return (
      <Container className="py-10">
        <PageSkeleton />
      </Container>
    );
  }
  return <WizardInner />;
}

function WizardInner() {
  const { locale, t, f } = useI18n();
  const router = useRouter();
  const search = useSearchParams();
  const aiEnabled = useAiEnabled();
  const urlCase = search.get("case");
  const urlStep = Number(search.get("step") ?? "1");

  const [caseId, setCaseId] = useState<string | null>(urlCase);
  const [caseRec, setCaseRec] = useState<CaseRecord | null>(null);
  // Without a case the draft is read straight from this browser; with a case it is merged with the server copy below.
  const [saved, setSaved] = useState<Saved | null>(() => {
    if (urlCase) return null;
    const draft = store.get<Saved>(keyFor(null)) ?? blankSaved();
    // The home page problem box sends its text as ?q=; it starts (or replaces) the draft description.
    const q = search.get("q")?.trim();
    return q ? { ...draft, intake: { ...draft.intake, description: q.slice(0, 5000) } } : draft;
  });
  const [step, setStep] = useState<number>(urlCase ? Math.min(Math.max(urlStep || 1, 1), 4) : 1);
  const [tool, setTool] = useState<ToolRecord | null>(null);
  const [result, setResult] = useState<ResultRecord | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [touched, setTouched] = useState(false);
  const [aiState, setAiState] = useState<"" | "busy" | "failed">("");
  const [fileBusy, setFileBusy] = useState(false);
  const [autoRunning, setAutoRunning] = useState(false);
  const [autoInterpret, setAutoInterpret] = useState(false);
  const [toolList, setToolList] = useState<ToolSummary[]>([]);
  const loaded = useRef(false);

  // Load saved state (and the case from the server when there is one).
  useEffect(() => {
    if (loaded.current || !urlCase) return;
    loaded.current = true;
    const local = store.get<Saved>(keyFor(urlCase));
    const base: Saved = local ?? blankSaved();
    api
      .getCase(urlCase)
      .then((c) => {
        setCaseRec(c);
        const intake = local?.intake ?? {
          ...blankIntake,
          description: c.problem_description,
          title: c.title,
          process: c.context.process ?? "",
          product: c.context.product ?? "",
          goal: c.context.goal ?? "",
          data_type: c.context.data_type ?? "",
          urgency: c.context.urgency ?? "",
        };
        const latest = c.results[0];
        setSaved({
          ...base,
          intake,
          selectedSlug: base.selectedSlug ?? c.selected_tool_slug ?? c.recommendation?.top.slug ?? null,
          resultId: base.resultId ?? latest?.id ?? null,
          reached: Math.max(base.reached, latest ? 4 : c.selected_tool_slug ? 3 : 2),
        });
      })
      .catch((e: ApiError) => {
        setError(errorText(t, e.code));
        setSaved(base);
      });
  }, [urlCase, t]);

  // All 54 tools for the "I already know my tool" and "choose another tool" pickers.
  useEffect(() => {
    api
      .listTools()
      .then((r) => setToolList(r.items))
      .catch(() => setToolList([]));
  }, []);

  // Persist on every change so going back never loses input.
  useEffect(() => {
    if (saved) store.set(keyFor(caseId), persistable(saved));
  }, [saved, caseId]);

  // Keep the URL in step with the wizard (reload-safe, shareable within this browser).
  useEffect(() => {
    if (!saved) return;
    const params = new URLSearchParams();
    if (caseId) params.set("case", caseId);
    params.set("step", String(step));
    const next = `?${params}`;
    if (next !== window.location.search) router.replace(next, { scroll: false });
  }, [caseId, step, saved, router]);

  // Load the selected tool definition when we need it.
  const slug = saved?.selectedSlug ?? null;
  useEffect(() => {
    if (!slug || step < 3) return;
    let live = true;
    loadTool(slug)
      .then((tr) => live && setTool(tr))
      .catch(() => live && setError(t.errors.generic));
    return () => {
      live = false;
    };
  }, [slug, step, t]);

  // Load the latest result when landing on step 4.
  const resultId = saved?.resultId ?? null;
  useEffect(() => {
    if (step !== 4 || !resultId || result?.id === resultId) return;
    api
      .getResult(resultId)
      .then(setResult)
      .catch((e: ApiError) => setError(errorText(t, e.code)));
  }, [step, resultId, result?.id, t]);

  const go = useCallback((n: number) => {
    setError("");
    setStep(n);
    window.scrollTo({ top: 0 });
  }, []);

  const patchSaved = (fn: (s: Saved) => Saved) => setSaved((s) => (s ? fn(s) : s));
  const setIntake = (patch: Partial<Intake>) => patchSaved((s) => ({ ...s, intake: { ...s.intake, ...patch } }));

  if (!saved) {
    return (
      <Container className="py-10">
        <PageSkeleton />
      </Container>
    );
  }
  const intake = saved.intake;

  async function submitIntake() {
    setTouched(true);
    if (intake.description.trim().length < 3) return;
    setBusy(true);
    setError("");
    const context = Object.fromEntries(
      Object.entries({ process: intake.process, product: intake.product, goal: intake.goal, data_type: intake.data_type, urgency: intake.urgency }).filter(([, v]) => v),
    );
    try {
      let c: CaseRecord;
      const body = { problem_description: intake.description, title: intake.title || null, context, data_profile: intake.profile };
      if (caseId && caseRec) {
        c = await api.updateCase(caseId, body);
      } else {
        c = await api.createCase({ ...body, language: locale, entry_path: intake.toolSlug ? "direct" : "guided" });
        store.remove(keyFor(null));
        setCaseId(c.id);
      }
      setCaseRec(c);
      patchSaved((s) => ({ ...s, selectedSlug: s.selectedSlug && c.tools.some((x) => x.slug === s.selectedSlug) ? s.selectedSlug : c.recommendation?.top.slug ?? null, reached: Math.max(s.reached, 2) }));
      if (intake.toolSlug) {
        await chooseTool(intake.toolSlug, { caseIdOverride: c.id, found: c.recommendation?.description_data ?? null });
        return;
      }
      go(2);
      if (intake.useAi && aiEnabled) runUnderstand(c.id);
    } catch (e) {
      setError(errorText(t, (e as ApiError).code));
    } finally {
      setBusy(false);
    }
  }

  async function onIntakeFile(file: File | undefined) {
    if (!file) return;
    if (file.size > 3 * 1024 * 1024) {
      setError(t.errors.tooLarge);
      return;
    }
    setFileBusy(true);
    setError("");
    try {
      const upload = { filename: file.name, content_b64: await fileToBase64(file), size: file.size };
      const res = await api.parseAny(upload);
      if (!res.ok || !res.profile) {
        setError(res.errors.map((e) => pick(e.message, locale)).join(" ") || t.errors.generic);
        return;
      }
      setIntake({ upload, profile: res.profile });
    } catch (e) {
      setError(errorText(t, (e as ApiError).code));
    } finally {
      setFileBusy(false);
    }
  }

  /** Prepares the data step for a tool: loads the file attached at intake (or AI-extracted rows) and checks it. */
  async function prepareData(tr: ToolRecord, hint?: AIUnderstanding["extraction"], found?: DescriptionData | null): Promise<DataState> {
    const base = emptyData(tr);
    if (tr.status !== "working" || tr.inputs_schema.columns.length === 0) return base;
    let data: DataState = base;
    // Numbers written in the description are read like a small attached file when there is no file and no AI reading.
    // Label/number pairs and measurement lists only suit tools that calculate with numbers (not SWOT, 5 Whys…).
    const needsNumbers = tr.inputs_schema.columns.some((c) => c.required && (c.type === "number" || c.type === "integer"));
    const useFound = found && (found.source === "table" || needsNumbers) && !(hint && hint.rows.length);
    const upload = intake.upload ?? (useFound ? descriptionUpload(found.csv) : null);
    if (upload) {
      const parsed = await api.parse(tr.slug, upload, null);
      // AI column hints refer to the sheet it was shown; ignore them if this tool reads a different sheet.
      const sameSheet = !intake.profile?.sheet || parsed.table?.sheet === intake.profile.sheet;
      const hinted = sameSheet ? Object.fromEntries(Object.entries(hint?.mapping ?? {}).filter(([, v]) => v != null)) : {};
      const mapping = parsed.ok ? { ...(parsed.mapping ?? {}), ...hinted } : null;
      data = { ...base, mode: "upload", upload, parsed, mapping, hasHeader: parsed.ok ? parsed.table!.has_header : null, sheet: parsed.ok ? parsed.table!.sheet ?? null : null };
    } else if (hint && hint.rows.length) {
      data = { ...base, mode: "manual", rows: hint.rows };
    }
    if (hint && Object.keys(hint.params).length) data = { ...data, params: { ...data.params, ...hint.params } };
    if (data.upload || data.rows.length) {
      const validated = await api.validate(tr.slug, sourceOf(data), data.params);
      data = { ...data, validated, validatedKey: dataKey(data) };
    }
    return data;
  }

  async function chooseTool(s: string, opts: { caseIdOverride?: string; hint?: AIUnderstanding["extraction"]; autoRun?: boolean; found?: DescriptionData | null } = {}) {
    const id = opts.caseIdOverride ?? caseId;
    const found = opts.found !== undefined ? opts.found : caseRec?.recommendation?.description_data;
    if (!id) return;
    setBusy(true);
    setError("");
    try {
      await api.updateCase(id, { selected_tool_slug: s });
      const tr = await loadTool(s);
      setTool(tr);
      const existing = saved?.dataBySlug[s];
      const keep = existing && (existing.upload || existing.rows.length) && (!intake.upload || existing.mode === "manual" || existing.upload?.filename === intake.upload.filename) && !opts.hint;
      const data = keep ? existing : await prepareData(tr, opts.hint, found);
      patchSaved((st) => ({ ...st, selectedSlug: s, reached: Math.max(st.reached, 3), dataBySlug: { ...st.dataBySlug, [s]: data } }));
      const ready = data.validated?.ok && (data.upload || data.rows.length);
      if (opts.autoRun && ready) {
        setAutoRunning(true);
        go(3);
        const r = await api.run(s, sourceOf(data), data.params, id);
        setResult(r);
        setAutoInterpret(aiEnabled);
        patchSaved((st) => ({ ...st, resultId: r.id, reached: 4 }));
        go(4);
      } else {
        go(3);
      }
    } catch (e) {
      setError(errorText(t, (e as ApiError).code));
    } finally {
      setAutoRunning(false);
      setBusy(false);
    }
  }

  async function runUnderstand(id: string) {
    setAiState("busy");
    try {
      const res = await api.understand(id);
      if (res.ok && res.understanding) {
        setCaseRec((c) => (c ? { ...c, ai_understanding: res.understanding! } : c));
        setAiState("");
      } else setAiState("failed");
    } catch {
      setAiState("failed");
    }
  }

  /** User confirmed the assistant's reading: use its tool and mapping, run the engine and summarise. */
  async function confirmUnderstanding(u: AIUnderstanding) {
    if (!caseId) return;
    const c = await api.updateCase(caseId, { ai_understanding_confirmed: true });
    setCaseRec(c);
    await chooseTool(u.recommended.slug, { hint: u.extraction, autoRun: true });
  }

  const rec = caseRec?.recommendation;
  const understanding = caseRec?.ai_understanding;
  const options = rec ? [rec.top, ...rec.alternatives] : [];
  const data = slug ? saved.dataBySlug[slug] ?? emptyData(tool) : null;

  return (
    <>
      <Stepper step={step} reached={saved.reached} onGo={go} />
      <Container className="py-8 sm:py-10">
        {error && (
          <div className="mb-6">
            <Notice tone="danger">{error}</Notice>
          </div>
        )}

        {step === 1 && (
          <form
            className="max-w-3xl space-y-6"
            onSubmit={(e) => {
              e.preventDefault();
              submitIntake();
            }}
            noValidate
          >
            <div>
              <h1 className="text-[1.75rem] font-semibold sm:text-[2rem]">{t.intake.title}</h1>
              <p className="mt-2 text-[1.0625rem] text-ink-2">{t.intake.lead}</p>
            </div>
            <div>
              <label htmlFor="description" className="q-label">
                {t.intake.description} <span className="text-danger">*</span>
              </label>
              <textarea
                id="description"
                required
                className="q-input min-h-[160px] text-[1.0625rem]"
                dir="auto"
                value={intake.description}
                aria-invalid={touched && intake.description.trim().length < 3}
                aria-describedby="description-help"
                onChange={(e) => setIntake({ description: e.target.value })}
              />
              <p id="description-help" className={`mt-1 text-sm ${touched && intake.description.trim().length < 3 ? "text-danger" : "text-muted"}`}>
                {touched && intake.description.trim().length < 3 ? t.intake.descriptionError : t.intake.descriptionHelp}
              </p>
            </div>
            <div className="q-card space-y-3 p-4 sm:p-5">
              <p className="q-label mb-0">{t.intake.dataTitle}</p>
              <p className="q-help">{t.intake.dataHelp}</p>
              {intake.upload && intake.profile ? (
                <div className="flex flex-wrap items-center gap-3 rounded-q border border-accent/30 bg-accent-soft px-3 py-2 text-sm">
                  <span className="flex-1" dir="auto">
                    {f(t.intake.dataSummary, { name: intake.profile.sheet ? `${intake.upload.filename} › ${intake.profile.sheet}` : intake.upload.filename, rows: intake.profile.row_count, cols: intake.profile.headers.slice(0, 6).join(locale === "ar" ? "، " : ", ") })}
                    {(intake.profile.sheets?.filter((s) => s.kind !== "empty").length ?? 0) > 1 && (
                      <span className="mt-1 block text-xs text-muted">
                        {t.intake.dataSheets}:{" "}
                        {intake.profile.sheets!
                          .filter((s) => s.kind !== "empty")
                          .map((s) => `${s.name} (${t.execute.sheetKinds[s.kind]})`)
                          .join(locale === "ar" ? "، " : ", ")}
                      </span>
                    )}
                  </span>
                  <button type="button" className="q-btn q-btn-ghost min-h-[36px] text-sm" onClick={() => setIntake({ upload: null, profile: null })}>
                    {t.intake.dataRemove}
                  </button>
                </div>
              ) : (
                <div
                  className="rounded-q-lg border-2 border-dashed border-line-strong bg-bg/60 px-4 py-6 text-center"
                  onDragOver={(e) => e.preventDefault()}
                  onDrop={(e) => {
                    e.preventDefault();
                    onIntakeFile(e.dataTransfer.files?.[0]);
                  }}
                >
                  <input id="intake-file" type="file" accept=".csv,.tsv,.txt,.xlsx,.json" className="sr-only" onChange={(e) => onIntakeFile(e.target.files?.[0])} />
                  <Icon name="upload" size={26} className="mx-auto mb-3 text-muted" />
                  <label htmlFor="intake-file" className="q-btn q-btn-secondary cursor-pointer">
                    {fileBusy ? t.intake.dataReading : t.intake.dataChoose}
                  </label>
                  <p className="mt-2 text-xs text-muted">{t.intake.dataDrop}</p>
                </div>
              )}
              <FileFormatsHelp />
            </div>
            <div>
              <label htmlFor="tool-pick" className="q-label">
                {t.intake.toolTitle}
              </label>
              <select id="tool-pick" className="q-input" value={intake.toolSlug} onChange={(e) => setIntake({ toolSlug: e.target.value })}>
                <option value="">{t.intake.toolNone}</option>
                {toolList.map((tl) => (
                  <option key={tl.slug} value={tl.slug}>
                    {tl.number}. {tl.name[locale]}
                  </option>
                ))}
              </select>
              <p className="q-help mt-1">{t.intake.toolHelp}</p>
            </div>
            <details className="q-card p-4 sm:p-5" open={Boolean(intake.process || intake.product || intake.goal || intake.data_type || intake.title)}>
              <summary className="cursor-pointer font-semibold">{t.intake.optional}</summary>
              <div className="mt-4 grid gap-4 sm:grid-cols-2">
                <div className="sm:col-span-2">
                  <label htmlFor="title" className="q-label">
                    {t.intake.titleLabel}
                  </label>
                  <input id="title" className="q-input" dir="auto" placeholder={t.intake.titlePlaceholder} value={intake.title} onChange={(e) => setIntake({ title: e.target.value })} />
                </div>
                <div>
                  <label htmlFor="process" className="q-label">
                    {t.intake.process}
                  </label>
                  <input id="process" className="q-input" dir="auto" value={intake.process} onChange={(e) => setIntake({ process: e.target.value })} />
                </div>
                <div>
                  <label htmlFor="product" className="q-label">
                    {t.intake.product}
                  </label>
                  <input id="product" className="q-input" dir="auto" value={intake.product} onChange={(e) => setIntake({ product: e.target.value })} />
                </div>
                <div>
                  <label htmlFor="goal" className="q-label">
                    {t.intake.goal}
                  </label>
                  <select id="goal" className="q-input" value={intake.goal} onChange={(e) => setIntake({ goal: e.target.value })}>
                    {Object.entries(t.intake.goals).map(([k, v]) => (
                      <option key={k} value={k}>
                        {v}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label htmlFor="data_type" className="q-label">
                    {t.intake.dataType}
                  </label>
                  <select id="data_type" className="q-input" value={intake.data_type} onChange={(e) => setIntake({ data_type: e.target.value })}>
                    {Object.entries(t.intake.dataTypes).map(([k, v]) => (
                      <option key={k} value={k}>
                        {v}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label htmlFor="urgency" className="q-label">
                    {t.intake.urgency}
                  </label>
                  <select id="urgency" className="q-input" value={intake.urgency} onChange={(e) => setIntake({ urgency: e.target.value })}>
                    {Object.entries(t.intake.urgencies).map(([k, v]) => (
                      <option key={k} value={k}>
                        {v}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
            </details>
            {aiEnabled && (
              <div className="rounded-q-lg border border-info/25 bg-info-soft p-4 sm:p-5">
                <label className="flex cursor-pointer items-start gap-3">
                  <input type="checkbox" className="mt-1 h-4 w-4 accent-[var(--q-accent)]" checked={intake.useAi} onChange={(e) => setIntake({ useAi: e.target.checked })} />
                  <span>
                    <span className="font-semibold">{t.intake.ai}</span>
                    <span className="mt-1 block text-sm text-muted">{t.intake.aiNote}</span>
                  </span>
                </label>
              </div>
            )}
            <button type="submit" className="q-btn q-btn-primary q-btn-lg w-full sm:w-auto" disabled={busy}>
              {busy ? t.intake.saving : intake.toolSlug ? t.intake.submitTool : t.intake.submit}
            </button>
          </form>
        )}

        {step === 2 && (
          <div className="max-w-4xl space-y-6">
            <div>
              <h1 className="text-[1.75rem] font-semibold sm:text-[2rem]">{t.recommend.title}</h1>
              <p className="mt-2 text-[1.0625rem] text-ink-2">{t.recommend.lead}</p>
            </div>
            {aiState === "busy" && <Notice tone="info">{t.recommend.aiWorking}</Notice>}
            {aiState === "failed" && <Notice tone="warning">{t.recommend.aiFailed}</Notice>}
            {understanding && (
              <section className="rounded-q-lg border border-info/25 bg-info-soft p-5">
                <div className="flex flex-wrap items-center gap-2">
                  <h2 className="font-semibold">{t.recommend.understoodTitle}</h2>
                  <span className="q-tag bg-surface text-info">{getExtra(locale).recommend.aiTag}</span>
                </div>
                <p className="mt-1 text-xs text-muted">{t.recommend.understoodLead}</p>
                <p className="mt-3">{understanding.restatement[locale]}</p>
                {understanding.questions.length > 0 && (
                  <>
                    <p className="mt-3 text-sm font-semibold">{t.recommend.questions}</p>
                    <ul className="mt-1 list-disc space-y-1 ps-5 text-sm text-ink-2">
                      {understanding.questions.map((q, i) => (
                        <li key={i}>{q[locale]}</li>
                      ))}
                    </ul>
                  </>
                )}
                {understanding.extraction && understanding.extraction.rows.length > 0 && (
                  <p className="mt-3 text-sm">{f(t.recommend.prefilled, { n: understanding.extraction.rows.length })}</p>
                )}
                <div className="mt-4 flex flex-wrap gap-3">
                  {understanding.confirmed ? (
                    <span className="inline-flex items-center gap-1.5 text-sm font-semibold text-accent-strong">
                      <Icon name="check" size={16} />
                      {t.recommend.understoodConfirmed}
                    </span>
                  ) : (
                    <button type="button" className="q-btn q-btn-secondary" onClick={() => confirmUnderstanding(understanding)}>
                      {t.recommend.understoodConfirm}
                    </button>
                  )}
                  <button type="button" className="q-btn q-btn-ghost" onClick={() => go(1)}>
                    {t.recommend.understoodEdit}
                  </button>
                </div>
              </section>
            )}
            {!rec ? (
              <PageSkeleton />
            ) : (
              <>
                {!rec.matched && <Notice tone="info">{t.recommend.general}</Notice>}
                <p className="text-sm text-muted">
                  {t.recommend.category}: <span className="font-semibold text-ink">{rec.category_label[locale]}</span>
                </p>
                <fieldset className="space-y-3">
                  <legend className="sr-only">{t.recommend.title}</legend>
                  {options.map((o, i) => {
                    const checked = (saved.selectedSlug ?? rec.top.slug) === o.slug;
                    return (
                      <label
                        key={o.slug}
                        className={`q-card q-card-link flex cursor-pointer gap-3 p-4 sm:p-5 ${checked ? "border-accent bg-accent-soft/40 ring-1 ring-accent" : ""}`}
                      >
                        <input
                          type="radio"
                          name="tool"
                          className="mt-1.5 h-4 w-4 accent-[var(--q-accent)]"
                          checked={checked}
                          onChange={() => patchSaved((s) => ({ ...s, selectedSlug: o.slug }))}
                        />
                        <span className="flex-1">
                          <span className="flex flex-wrap items-center gap-2">
                            {i === 0 && <span className="q-tag bg-accent text-on-accent">{t.recommend.best}</span>}
                            <span className={i === 0 ? "text-[1.0625rem] font-semibold" : "font-semibold"}>{o.name[locale]}</span>
                            <StatusBadge kind={o.status === "working" ? "calculation" : "guidance"} t={t} />
                          </span>
                          <span className="mt-1.5 block text-sm text-ink-2">{pick(o.reason, locale)}</span>
                          <span className="mt-2.5 flex items-center gap-2 text-xs text-muted">
                            <span>{t.recommend.confidence}</span>
                            <span aria-hidden="true" className="h-1.5 w-24 overflow-hidden rounded-full bg-line">
                              <span className="block h-full rounded-full bg-accent" style={{ width: `${Math.round(o.confidence * 100)}%` }} />
                            </span>
                            <span className="num font-semibold text-ink-2">{Math.round(o.confidence * 100)}%</span>
                          </span>
                        </span>
                      </label>
                    );
                  })}
                </fieldset>
                {rec.used_file && intake.upload && <p className="text-sm text-muted">{f(t.recommend.fromFile, { name: intake.upload.filename })}</p>}
                <div>
                  <label htmlFor="other-tool" className="q-label">
                    {t.recommend.other}
                  </label>
                  <select
                    id="other-tool"
                    className="q-input"
                    value={options.some((o) => o.slug === saved.selectedSlug) ? "" : saved.selectedSlug ?? ""}
                    onChange={(e) => e.target.value && patchSaved((s) => ({ ...s, selectedSlug: e.target.value }))}
                  >
                    <option value="">—</option>
                    {toolList.map((tl) => (
                      <option key={tl.slug} value={tl.slug}>
                        {tl.number}. {tl.name[locale]}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="flex flex-wrap items-center gap-4">
                  <button type="button" className="q-btn q-btn-primary q-btn-lg" disabled={busy || !caseId} onClick={() => chooseTool(saved.selectedSlug ?? rec.top.slug)}>
                    {f(t.recommend.use, {
                      tool:
                        options.find((o) => o.slug === (saved.selectedSlug ?? rec.top.slug))?.name[locale] ??
                        toolList.find((x) => x.slug === saved.selectedSlug)?.name[locale] ??
                        "",
                    })}
                  </button>
                  <button type="button" className="q-btn q-btn-ghost" onClick={() => go(1)}>
                    {t.execute.back}
                  </button>
                  <Link href={`/${locale}/tools`} className="text-sm font-semibold text-accent-strong hover:underline">
                    {t.recommend.browse}
                  </Link>
                </div>
              </>
            )}
          </div>
        )}

        {step === 3 && (
          <div className="space-y-6">
            <div>
              <p className="q-eyebrow">{tool?.name[locale]}</p>
              <h1 className="mt-1 text-[1.75rem] font-semibold sm:text-[2rem]">{t.execute.title}</h1>
              <p className="mt-2 text-[1.0625rem] text-ink-2">{t.execute.lead}</p>
            </div>
            {autoRunning && <Notice tone="info">{t.recommend.autoRun}</Notice>}
            {tool && data?.upload && intake.upload && data.upload.filename === intake.upload.filename && (
              <Notice tone="success">{f(t.execute.fromIntake, { name: intake.upload.filename })}</Notice>
            )}
            {tool && data?.upload && data.upload.filename === DESCRIPTION_FILE && (
              <Notice tone="success">{f(t.execute.fromDescription, { n: data.parsed?.table?.row_count ?? 0 })}</Notice>
            )}
            {!tool || !data || tool.slug !== slug ? (
              <PageSkeleton />
            ) : (
              <ToolRunner
                tool={tool}
                data={data}
                caseId={caseId}
                setData={(fn) => patchSaved((s) => ({ ...s, dataBySlug: { ...s.dataBySlug, [tool.slug]: fn(s.dataBySlug[tool.slug] ?? emptyData(tool)) } }))}
                onResult={(r) => {
                  setResult(r);
                  patchSaved((s) => ({ ...s, resultId: r.id, reached: 4 }));
                  go(4);
                }}
              />
            )}
            <button type="button" className="q-btn q-btn-ghost" onClick={() => go(2)}>
              {t.execute.back}
            </button>
          </div>
        )}

        {step === 4 && (
          <div className="space-y-6">
            <h1 className="text-[1.75rem] font-semibold sm:text-[2rem]">{t.results.title}</h1>
            {!result ? (
              resultId ? <PageSkeleton /> : <Notice tone="info">{t.cases.noResults}</Notice>
            ) : (
              <ResultsView result={result} toolName={tool?.name[locale] ?? result.tool_slug} onFixData={() => go(3)} aiEnabled={aiEnabled} autoInterpret={autoInterpret} />
            )}
            <div className="flex flex-wrap gap-4">
              <button type="button" className="q-btn q-btn-secondary" onClick={() => go(3)}>
                {t.results.runAgain}
              </button>
              {caseId && (
                <Link href={`/${locale}/cases/${caseId}`} className="q-btn q-btn-ghost">
                  {t.results.openCase}
                </Link>
              )}
            </div>
          </div>
        )}
      </Container>
    </>
  );
}
