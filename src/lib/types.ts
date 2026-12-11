import type { L10n } from "@/i18n/config";

export type ToolStatus = "working" | "guidance_only";
export type EngineKind = "calculation" | "worksheet" | "guidance";

export interface FieldSpec {
  key: string;
  label: L10n;
  type: "string" | "text" | "number" | "integer" | "select";
  required: boolean;
  min?: number;
  max?: number;
  help?: L10n;
  default?: string | number;
  options?: { value: string; label: L10n }[];
  aliases?: string[];
}

export interface InputsSchema {
  columns: FieldSpec[];
  params: FieldSpec[];
  min_rows: number;
  example: { rows: Record<string, unknown>[]; params: Record<string, unknown> };
}

export interface ToolRecord {
  number: number;
  slug: string;
  category: string;
  category_label: L10n;
  name: L10n;
  description: L10n;
  when_to_use: L10n;
  data_requirements: L10n;
  guidance: { en: string[]; ar: string[] };
  status: ToolStatus;
  engine_kind: EngineKind;
  inputs_schema: InputsSchema;
  accepted_formats: string[];
  engine_version: string | null;
}

export type ToolSummary = Pick<ToolRecord, "number" | "slug" | "category" | "category_label" | "name" | "description" | "status" | "engine_kind">;

export interface Recommendation {
  rank: number;
  slug: string;
  name: L10n;
  category: string;
  status: ToolStatus;
  score: number;
  confidence: number;
  matched_terms: string[];
  file_fit?: number;
  reason: L10n;
}

export interface ClassifyResult {
  category: string;
  category_label: L10n;
  matched: boolean;
  used_file?: boolean;
  top: Recommendation;
  alternatives: Recommendation[];
  /** Data written in the description itself (a pasted table, "scratches 330, dents 260", a list of measurements). */
  description_data?: { source: "table" | "pairs" | "values"; headers: string[]; rows: string[][]; csv: string } | null;
}

export interface AIUnderstanding {
  restatement: L10n;
  problem_type: string;
  recommended: { slug: string; reason: L10n };
  alternatives: { slug: string; reason: L10n }[];
  questions: L10n[];
  extraction?: { mapping: Record<string, number | null>; rows: Record<string, string>[]; params: Record<string, string>; notes: L10n[] };
  confirmed: boolean;
}

export interface CaseSummary {
  id: string;
  title: string;
  problem_description: string;
  language: string;
  entry_path: "guided" | "direct";
  detected_category: string | null;
  selected_tool_slug: string | null;
  status: string;
  created_at: string;
  updated_at: string;
  result_count: number;
}

export interface CaseRecord extends CaseSummary {
  context: Record<string, string>;
  recommendation: ClassifyResult | null;
  ai_understanding: AIUnderstanding | null;
  tools: { slug: string; rank: number; score: number; reason: L10n; selected: boolean }[];
  results: { id: string; tool_slug: string; status: ResultStatus; created_at: string; headline: L10n | null }[];
}

export type ResultStatus = "success" | "failed_validation" | "guidance_only";

export interface EngineError {
  code: string;
  message: L10n;
  row?: number;
  column?: string;
}

export interface Metric {
  key: string;
  label: L10n;
  value: number | string;
  display: string | L10n;
  unit?: string;
}

export interface Table {
  key: string;
  title: L10n;
  columns: { key: string; label: L10n }[];
  rows: Record<string, unknown>[];
}

export interface Chart {
  key: string;
  title: L10n;
  figures: { en: PlotlyFigure; ar: PlotlyFigure };
}

export interface PlotlyFigure {
  data: Record<string, unknown>[];
  layout: Record<string, unknown>;
}

export interface Insight {
  id: string;
  severity: "critical" | "warning" | "positive" | "info";
  text: L10n;
}

export interface EngineOutput {
  status: ResultStatus;
  summary: Record<string, unknown>;
  metrics: Metric[];
  tables: Table[];
  charts: Chart[];
  insights: Insight[];
  warnings: { code: string; message: L10n }[];
  errors: EngineError[];
  guidance?: { steps: { en: string[]; ar: string[] }; when_to_use: L10n; data_requirements: L10n };
  engine_version?: string;
}

export interface ResultRecord {
  id: string;
  tool_slug: string;
  case_id: string | null;
  status: ResultStatus;
  input_raw: { filename: string; size: number; format: string; encoding: string | null } | null;
  input_parsed: { kind: string; rows?: Record<string, unknown>[]; mapping?: Record<string, number | null>; params?: Record<string, unknown> };
  output: EngineOutput;
  interpretation: { headline: L10n; summary: L10n; next_steps: L10n[]; provenance: Record<string, unknown> } | null;
  provenance: Record<string, unknown>;
  engine_version: string;
  checksum: string;
  created_at: string;
}

export interface ParsedTable {
  headers: string[];
  rows: string[][];
  row_count: number;
  column_count: number;
  format: string;
  delimiter: string | null;
  encoding: string | null;
  has_header: boolean;
  warnings: { code: string; message: L10n }[];
  sheet?: string | null;
  sheets?: SheetInfo[];
  notes?: string[];
}

export interface SheetInfo {
  name: string;
  kind: "data" | "text" | "notes" | "empty";
  rows: number;
  columns: number;
  numeric_columns: number;
  headers?: string[];
}

export interface DataProfile {
  filename?: string | null;
  headers: string[];
  columns: { name: string; numeric: boolean; distinct: number; filled: number }[];
  row_count: number;
  has_header: boolean;
  rows: string[][];
  sheet?: string | null;
  sheets?: SheetInfo[];
  notes?: string[];
}

export interface ParseResponse {
  ok: boolean;
  filename?: string;
  size?: number;
  table?: ParsedTable;
  mapping?: Record<string, number | null>;
  profile?: DataProfile;
  column_errors?: EngineError[];
  errors: EngineError[];
}

export interface ValidateResponse {
  ok: boolean;
  rows: Record<string, unknown>[];
  row_count: number;
  errors: EngineError[];
  warnings: { code: string; message: L10n }[];
}

export interface Health {
  status: string;
  ai_enabled: boolean;
  limits: { max_upload_bytes: number; max_rows: number; formats: string[] };
}

/** Data-preparation plan proposed by the AI and executed (and re-checked) by the server. */
export interface TransformPlan {
  op: "direct" | "aggregate" | "unpivot";
  columns: Record<string, number | null>;
  filters: { source: number; op: "equals" | "not_equals"; values: string[] }[];
  measure: { column: string; agg: "count" | "sum" | "mean" | "min" | "max"; source: number | null } | null;
  values: number[];
  value_column: string | null;
  name_column: string | null;
}

export interface PrepareResponse {
  ok: boolean;
  code?: string | null;
  file_summary?: L10n;
  sheet?: string | null;
  plan?: TransformPlan;
  steps?: L10n[];
  warnings?: L10n[];
  confidence?: "high" | "medium" | "low";
  params?: Record<string, string>;
  rows?: Record<string, string>[];
  row_count?: number;
  source_rows?: number;
  errors: EngineError[];
  attempts?: number;
}
