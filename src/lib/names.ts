import type { L10n } from "@/i18n/config";
import { tools } from "./catalog";

/** Slug -> tool name, small enough to hand to client components. */
export const toolNames: Record<string, L10n> = Object.fromEntries(tools.map((t) => [t.slug, t.name]));
