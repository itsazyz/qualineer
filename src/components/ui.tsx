import Link from "next/link";
import type { CSSProperties } from "react";
import type { Dictionary } from "@/i18n/config";
import type { EngineKind } from "@/lib/types";

export function LogoMark({ size = 30 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true" focusable="false">
      <rect x="1" y="1" width="30" height="30" rx="7" fill="var(--q-accent)" />
      <path d="M6 22h20" stroke="#8DBB9C" strokeWidth="1.5" strokeDasharray="2 2" />
      <path d="M6 10h20" stroke="#8DBB9C" strokeWidth="1.5" strokeDasharray="2 2" />
      <path d="M6 17l4-3 4 2 4-5 4 3 4-2" fill="none" stroke="#fff" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function Logo({ href, tone = "ink" }: { href: string; tone?: "ink" | "light" }) {
  return (
    <Link href={href} className={`flex items-center gap-2.5 rounded-q font-bold ${tone === "light" ? "text-white" : "text-ink"}`} aria-label="Qualineer">
      <LogoMark />
      <span className="text-[18px] tracking-tight" dir="ltr">
        Qualineer
      </span>
    </Link>
  );
}

/* One icon family: Lucide-style geometry on a 24px grid, 1.75 stroke, round joins. */
const PATHS: Record<string, React.ReactNode> = {
  search: (
    <>
      <circle cx="11" cy="11" r="7" />
      <path d="M16.5 16.5L21 21" />
    </>
  ),
  globe: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18" />
    </>
  ),
  menu: <path d="M4 7h16M4 12h16M4 17h16" />,
  close: <path d="M6 6l12 12M18 6L6 18" />,
  chevron: <path d="M9 6l6 6-6 6" />,
  check: <path d="M5 12.5l4.5 4.5L19 7" />,
  upload: <path d="M12 15V4M7.5 8.5L12 4l4.5 4.5M4 15v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3" />,
  file: <path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8zM14 3v5h5M9 13h6M9 17h4" />,
  play: <path d="M8 5.5v13l10-6.5z" />,
  plus: <path d="M12 5v14M5 12h14" />,
  folder: <path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" />,
  grid: (
    <>
      <rect x="4" y="4" width="7" height="7" rx="1.5" />
      <rect x="13" y="4" width="7" height="7" rx="1.5" />
      <rect x="4" y="13" width="7" height="7" rx="1.5" />
      <rect x="13" y="13" width="7" height="7" rx="1.5" />
    </>
  ),
  help: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .9-1 1.6v.6M12 17h.01" />
    </>
  ),
  spark: <path d="M12 3.5l1.6 4.9 4.9 1.6-4.9 1.6L12 16.5l-1.6-4.9L5.5 10l4.9-1.6zM18.5 15.5l.7 2.1 2.1.7-2.1.7-.7 2.1-.7-2.1-2.1-.7 2.1-.7z" />,
  sun: (
    <>
      <circle cx="12" cy="12" r="4" />
      <path d="M12 2.5v2M12 19.5v2M4.6 4.6l1.4 1.4M18 18l1.4 1.4M2.5 12h2M19.5 12h2M4.6 19.4L6 18M18 6l1.4-1.4" />
    </>
  ),
  moon: <path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z" />,
  monitor: (
    <>
      <rect x="3" y="4" width="18" height="12" rx="2" />
      <path d="M8 20h8M12 16v4" />
    </>
  ),
  /* Category marks */
  statistical: <path d="M3 20h18M6 20v-5M10.5 20V6M15 20v-9M19.5 20v-3" />,
  root_cause: <path d="M2.5 12H17M6 12L3.5 7.5M10 12L7.5 7.5M6 12l-2.5 4.5M10 12l-2.5 4.5M13.5 12L11 7.5M13.5 12L11 16.5M17 8.5l4.5 3.5-4.5 3.5z" />,
  planning: (
    <>
      <rect x="3" y="4" width="7.5" height="7" rx="1.5" />
      <rect x="13.5" y="4" width="7.5" height="7" rx="1.5" />
      <rect x="3" y="14" width="7.5" height="7" rx="1.5" />
      <path d="M13.5 17.5H21M17.25 14v7" />
    </>
  ),
  strategic: (
    <>
      <circle cx="12" cy="12" r="9" />
      <circle cx="12" cy="12" r="5" />
      <circle cx="12" cy="12" r="1" />
    </>
  ),
  design_risk: <path d="M12 3l7 3v5c0 4.5-3 8-7 10-4-2-7-5.5-7-10V6zM12 8.5v4.5M12 16.5h.01" />,
  lean_ci: <path d="M20 12a8 8 0 0 1-14.3 4.9M4 12a8 8 0 0 1 14.3-4.9M18.5 3.5v3.8h-3.8M5.5 20.5v-3.8h3.8" />,
  customer: (
    <>
      <circle cx="9" cy="8" r="3.5" />
      <path d="M3 20c0-3.3 2.7-6 6-6s6 2.7 6 6M16 4.6a3.5 3.5 0 0 1 0 6.8M17.5 14.4c2 .8 3.5 2.9 3.5 5.6" />
    </>
  ),
  flow_value: (
    <>
      <rect x="3" y="3" width="6.5" height="6.5" rx="1.5" />
      <rect x="14.5" y="14.5" width="6.5" height="6.5" rx="1.5" />
      <path d="M9.5 6.25H14a2 2 0 0 1 2 2v6.25" />
    </>
  ),
};

export type IconName = keyof typeof PATHS;

/** Decorative by default. Pass `label` only when the icon carries meaning on its own. Directional icons pass `flip`. */
export function Icon({ name, size = 20, className = "", label, flip = false }: { name: string; size?: number; className?: string; label?: string; flip?: boolean }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.75"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={`shrink-0 ${flip ? "rtl:-scale-x-100" : ""} ${className}`}
      role={label ? "img" : undefined}
      aria-label={label}
      aria-hidden={label ? undefined : true}
      focusable="false"
    >
      {PATHS[name] ?? null}
    </svg>
  );
}

/** Colour coding for a tool category. Always rendered next to the category's text label. */
export function catStyle(category: string): CSSProperties {
  return { "--q-cat": `var(--q-cat-${category}, var(--q-line-strong))` } as CSSProperties;
}

export function CategoryDot({ category, className = "" }: { category: string; className?: string }) {
  return <span aria-hidden="true" style={catStyle(category)} className={`inline-block h-2 w-2 shrink-0 rounded-full bg-[var(--q-cat)] ${className}`} />;
}

export function StatusBadge({ kind, t }: { kind: EngineKind; t: Dictionary }) {
  const style =
    kind === "calculation"
      ? "bg-accent-soft text-accent-strong"
      : kind === "worksheet"
        ? "bg-info-soft text-info"
        : "bg-surface-2 text-muted";
  return (
    <span className={`inline-flex shrink-0 items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-semibold whitespace-nowrap ${style}`}>
      <span aria-hidden="true" className={`h-1.5 w-1.5 rounded-full ${kind === "calculation" ? "bg-accent" : kind === "worksheet" ? "bg-info" : "bg-muted"}`} />
      {t.status[kind]}
    </span>
  );
}

export function Skeleton({ className = "" }: { className?: string }) {
  return <div className={`q-skeleton ${className}`} aria-hidden="true" />;
}

export function PageSkeleton() {
  return (
    <div className="space-y-4" role="status" aria-live="polite">
      <Skeleton className="h-8 w-2/3" />
      <Skeleton className="h-4 w-full" />
      <Skeleton className="h-4 w-5/6" />
      <Skeleton className="h-48 w-full" />
    </div>
  );
}

export function Notice({ tone = "info", title, children }: { tone?: "info" | "warning" | "danger" | "success"; title?: string; children?: React.ReactNode }) {
  const styles = {
    info: "border-info/25 bg-info-soft",
    warning: "border-warn/25 bg-warn-soft",
    danger: "border-danger/25 bg-danger-soft",
    success: "border-accent/25 bg-accent-soft",
  }[tone];
  const bar = { info: "bg-info", warning: "bg-signal", danger: "bg-danger", success: "bg-accent" }[tone];
  return (
    <div className={`relative overflow-hidden rounded-q border py-3 ps-5 pe-4 ${styles}`} role={tone === "danger" ? "alert" : undefined}>
      <span aria-hidden="true" className={`absolute inset-y-0 start-0 w-1 ${bar}`} />
      {title && <p className="font-semibold">{title}</p>}
      {children && <div className="text-sm text-ink-2">{children}</div>}
    </div>
  );
}

export function Container({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return <div className={`mx-auto w-full max-w-6xl px-4 sm:px-6 ${className}`}>{children}</div>;
}

/** Page title band used by catalog, content and app pages. */
export function PageHeader({ title, lead, eyebrow, children }: { title: string; lead?: string; eyebrow?: React.ReactNode; children?: React.ReactNode }) {
  return (
    <div className="border-b border-line bg-surface">
      <Container className="py-8 sm:py-10">
        {eyebrow && <div className="mb-2">{eyebrow}</div>}
        <h1 className="text-[1.75rem] font-semibold sm:text-[2.125rem]">{title}</h1>
        {lead && <p className="mt-3 max-w-3xl text-[1.0625rem] text-ink-2">{lead}</p>}
        {children}
      </Container>
    </div>
  );
}
