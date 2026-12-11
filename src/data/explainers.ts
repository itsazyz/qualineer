import type { L10n } from "@/i18n/config";

/**
 * Plain-language explainers shown on every tool page, written for someone meeting the tool for the first time.
 * `what`: what the tool is, without jargon. `gives`: what Qualineer returns after a run.
 * `example`: a short realistic case with the outcome. "When to use" and "data needed" come from the catalog.
 */
export interface Explainer {
  what: L10n;
  gives: L10n;
  example: L10n;
}

import { PART1 } from "./explainers/part1";
import { PART2 } from "./explainers/part2";
import { PART3 } from "./explainers/part3";

export const EXPLAINERS: Record<string, Explainer> = { ...PART1, ...PART2, ...PART3 };
