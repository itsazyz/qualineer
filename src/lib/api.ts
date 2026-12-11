"use client";

import type {
  AIUnderstanding,
  CaseRecord,
  CaseSummary,
  ClassifyResult,
  Health,
  ParseResponse,
  PrepareResponse,
  ResultRecord,
  ToolSummary,
  TransformPlan,
  ValidateResponse,
} from "./types";

const DEVICE_KEY = "qualineer_device";

/** Random per-browser key that owns cases and results. Never leaves this browser except as a request header. */
export function deviceToken(): string {
  try {
    let token = localStorage.getItem(DEVICE_KEY);
    if (!token || token.length < 16) {
      const bytes = crypto.getRandomValues(new Uint8Array(24));
      token = Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
      localStorage.setItem(DEVICE_KEY, token);
    }
    return token;
  } catch {
    throw new ApiError("device_missing", 0);
  }
}

export class ApiError extends Error {
  constructor(
    public code: string,
    public status: number,
  ) {
    super(code);
  }
}

async function request<T>(path: string, init: RequestInit & { owned?: boolean } = {}): Promise<T> {
  const headers = new Headers(init.headers);
  if (init.body && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");
  if (init.owned !== false) headers.set("X-Device-Token", deviceToken());
  let res: Response;
  try {
    res = await fetch(path, { ...init, headers });
  } catch {
    throw new ApiError("network", 0);
  }
  if (!res.ok) {
    let code = res.status === 404 ? "not_found" : res.status === 429 ? "rate_limited" : res.status === 413 ? "too_large" : "generic";
    try {
      const body = await res.json();
      if (body?.detail?.code && res.status !== 404) code = body.detail.code;
    } catch {
      /* non-JSON error body */
    }
    throw new ApiError(code, res.status);
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

const json = (body: unknown) => JSON.stringify(body);

export interface SourcePayload {
  kind: "manual" | "upload" | "example";
  rows?: Record<string, unknown>[];
  upload?: { filename: string; content_b64: string };
  mapping?: Record<string, number | null>;
  has_header?: boolean | null;
  sheet?: string | null;
  transform?: TransformPlan;
}

export const api = {
  health: () => request<Health>("/api/health", { owned: false }),
  classify: (problem_description: string, context: Record<string, string>) =>
    request<ClassifyResult>("/api/classify", { method: "POST", owned: false, body: json({ problem_description, context }) }),
  createCase: (body: Record<string, unknown>) => request<CaseRecord>("/api/cases", { method: "POST", body: json(body) }),
  updateCase: (id: string, body: Record<string, unknown>) => request<CaseRecord>(`/api/cases/${id}`, { method: "PATCH", body: json(body) }),
  getCase: (id: string) => request<CaseRecord>(`/api/cases/${id}`),
  listCases: () => request<{ items: CaseSummary[] }>("/api/cases"),
  deleteCase: (id: string) => request<void>(`/api/cases/${id}`, { method: "DELETE" }),
  parseAny: (upload: { filename: string; content_b64: string }) =>
    request<ParseResponse>("/api/parse", { method: "POST", owned: false, body: json({ upload, has_header: null }) }),
  listTools: () => request<{ items: ToolSummary[] }>("/api/tools", { owned: false }),
  parse: (slug: string, upload: { filename: string; content_b64: string }, has_header: boolean | null, sheet?: string | null) =>
    request<ParseResponse>(`/api/parse/${slug}`, { method: "POST", owned: false, body: json({ upload, has_header, sheet: sheet ?? null }) }),
  validate: (slug: string, source: SourcePayload, params: Record<string, unknown>) =>
    request<ValidateResponse>(`/api/tools/${slug}/validate`, { method: "POST", owned: false, body: json({ source, params }) }),
  run: (slug: string, source: SourcePayload, params: Record<string, unknown>, case_id?: string | null) =>
    request<ResultRecord>(`/api/tools/${slug}/run`, { method: "POST", body: json({ source, params, case_id: case_id ?? null }) }),
  prepare: (slug: string, upload: { filename: string; content_b64: string }, opts: { has_header?: boolean | null; description?: string | null; note?: string | null }) =>
    request<PrepareResponse>(`/api/ai/prepare/${slug}`, {
      method: "POST",
      owned: false,
      body: json({ upload, has_header: opts.has_header ?? null, sheet: null, description: opts.description ?? null, note: opts.note ?? null }),
    }),
  getResult: (id: string) => request<ResultRecord>(`/api/results/${id}`),
  attach: (id: string, body: Record<string, unknown>) => request<CaseRecord>(`/api/results/${id}/attach`, { method: "POST", body: json(body) }),
  understand: (case_id: string, table_preview?: unknown) =>
    request<{ ok: boolean; code?: string; understanding?: AIUnderstanding }>("/api/ai/understand", { method: "POST", body: json({ case_id, table_preview }) }),
  interpret: (id: string) =>
    request<{ ok: boolean; code?: string; interpretation?: ResultRecord["interpretation"] }>(`/api/results/${id}/interpret`, { method: "POST" }),
};

/** Downloads an export with the device header and saves it under the server-provided file name. */
export async function downloadExport(resultId: string, formats: string[] | "all", lang: string): Promise<string> {
  const params = new URLSearchParams({ formats: formats === "all" ? "all" : formats.join(","), lang });
  let res: Response;
  try {
    res = await fetch(`/api/results/${resultId}/export?${params}`, { headers: { "X-Device-Token": deviceToken() } });
  } catch {
    throw new ApiError("network", 0);
  }
  if (!res.ok) throw new ApiError(res.status === 409 ? "result_not_exportable" : "generic", res.status);
  const name = res.headers.get("X-Filename") ?? "qualineer_export";
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
  return name;
}

export async function fetchReportHtml(resultId: string, lang: string): Promise<string> {
  const res = await fetch(`/api/results/${resultId}/export?formats=report_html&lang=${lang}`, { headers: { "X-Device-Token": deviceToken() } });
  if (!res.ok) throw new ApiError("generic", res.status);
  return res.text();
}

export function fileToBase64(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result).split(",", 2)[1] ?? "");
    reader.onerror = () => reject(reader.error);
    reader.readAsDataURL(file);
  });
}

export function textToBase64(text: string): string {
  const bytes = new TextEncoder().encode(text);
  let bin = "";
  bytes.forEach((b) => (bin += String.fromCharCode(b)));
  return btoa(bin);
}
