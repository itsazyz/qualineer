import data from "@/data/catalog.json";
import updates from "@/data/catalog-updates.json";
import type { L10n } from "@/i18n/config";
import type { ToolRecord, ToolSummary } from "./types";

// Generated from the API's catalog by `npm run catalog`; lets catalog pages render statically.
const catalog = data as unknown as { categories: Record<string, L10n>; tools: ToolRecord[] };

export const categories = catalog.categories;
// Tool records changed since catalog.json was last exported (currently: the flowchart became a working worksheet).
// They replace the exported ones; the next `npm run catalog` writes them into catalog.json and this list can be emptied.
const updated = new Map((updates as unknown as { tools: ToolRecord[] }).tools.map((t) => [t.slug, t]));
export const tools: ToolRecord[] = catalog.tools.map((t) => updated.get(t.slug) ?? t);
export const toolBySlug = (slug: string): ToolRecord | undefined => tools.find((t) => t.slug === slug);

export const summaries: ToolSummary[] = tools.map(({ number, slug, category, category_label, name, description, status, engine_kind }) => ({
  number,
  slug,
  category,
  category_label,
  name,
  description,
  status,
  engine_kind,
}));

export const workingCount = tools.filter((t) => t.status === "working").length;
export const POPULAR = ["pareto", "fishbone", "control-charts-variables", "process-capability", "pfmea", "vsm", "5-whys", "spaghetti-diagram"];
