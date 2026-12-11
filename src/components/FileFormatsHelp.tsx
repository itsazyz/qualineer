"use client";

import { useI18n } from "./I18nProvider";

/** Plain-language list of the file types and layout rules the parser accepts. */
export function FileFormatsHelp({ open = false }: { open?: boolean }) {
  const { t } = useI18n();
  return (
    <details className="rounded-q border border-line bg-surface-2 px-4 py-3 text-sm" open={open}>
      <summary className="cursor-pointer font-semibold">{t.formats.title}</summary>
      <p className="mt-2 text-ink-2">{t.formats.types}</p>
      <ul className="mt-2 list-disc space-y-1 ps-5 text-ink-2">
        {t.formats.rules.map((r) => (
          <li key={r}>{r}</li>
        ))}
      </ul>
    </details>
  );
}
