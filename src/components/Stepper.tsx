"use client";

import { useI18n } from "./I18nProvider";
import { Icon } from "./ui";

/** Persistent four-step progress bar. Completed steps can be revisited without losing data. */
export function Stepper({ step, reached, onGo }: { step: number; reached: number; onGo: (n: number) => void }) {
  const { t } = useI18n();
  return (
    <nav aria-label={t.stepper.label} className="border-b border-line bg-surface">
      <ol className="mx-auto flex max-w-6xl items-center gap-1 overflow-x-auto px-4 py-2.5 sm:px-6">
        {t.stepper.steps.map((label, i) => {
          const n = i + 1;
          const current = n === step;
          const done = n < step || (n <= reached && n !== step);
          const reachable = n <= reached;
          return (
            <li key={label} className="flex min-w-0 flex-1 items-center gap-1">
              <button
                type="button"
                disabled={!reachable || current}
                onClick={() => onGo(n)}
                aria-current={current ? "step" : undefined}
                className={`flex min-h-[44px] w-full min-w-0 items-center gap-2.5 rounded-q px-2 text-start text-sm transition-colors duration-150 disabled:cursor-default ${
                  current ? "font-semibold text-ink" : reachable ? "text-ink-2 hover:bg-surface-2" : "text-muted"
                }`}
              >
                <span
                  className={`num inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-full border-2 text-xs font-bold ${
                    current ? "border-accent bg-accent text-on-accent" : done ? "border-accent bg-accent-soft text-accent-strong" : "border-line-strong text-muted"
                  }`}
                >
                  {done && !current ? <Icon name="check" size={14} className="stroke-[2.5]" /> : n}
                </span>
                <span className="truncate">{label}</span>
                <span className="sr-only">{current ? `(${t.stepper.current})` : done ? `(${t.stepper.done})` : ""}</span>
              </button>
              {n < 4 && <span aria-hidden="true" className={`hidden h-0.5 w-8 shrink-0 rounded-full sm:block ${n < step || n < reached ? "bg-accent/60" : "bg-line-strong"}`} />}
            </li>
          );
        })}
      </ol>
    </nav>
  );
}
