"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import type { PlotlyFigure } from "@/lib/types";
import { useResolvedTheme } from "./ThemeToggle";
import { Skeleton } from "./ui";

/* Engine figures use a fixed light palette (also used for exports). In dark mode the same colours are swapped for
   their dark-theme counterparts; boxes with their own pastel fill (risk levels) keep dark text. */
const DARK: Record<string, string> = {
  "#FFFFFF": "#141D19",
  WHITE: "#141D19",
  "#1B2620": "#E6EEE9",
  "#5E6B64": "#A3B3AA",
  "#E3E8E4": "#26332D",
  "#C7D0CA": "#35453D",
  "#A9B5AD": "#55665E",
  "#1F6B45": "#3FAE7F",
  "#8DBB9C": "#2F6D50",
  "#E3F1EA": "#163A2B",
  "#FDF3E6": "#3A2A15",
  "#FDF1EF": "#3D1D1A",
  "#8A9690": "#6B7C74",
  "#2F5D8A": "#8FBBE9",
  "#B25E09": "#E6964B",
  "#B42318": "#F3897D",
  "#F2F6F3": "#1B2621",
};

function swap(v: unknown, keepFont = false, key = ""): unknown {
  if (typeof v === "string") return keepFont && key === "color" ? v : (DARK[v.toUpperCase()] ?? v);
  if (Array.isArray(v)) return v.map((x) => swap(x, keepFont, key));
  if (v && typeof v === "object") {
    const out: Record<string, unknown> = {};
    for (const [k, x] of Object.entries(v)) out[k] = k === "font" && keepFont ? x : swap(x, keepFont, k);
    return out;
  }
  return v;
}

function darkFigure(fig: PlotlyFigure): PlotlyFigure {
  const layout = fig.layout as Record<string, unknown> & { annotations?: Record<string, unknown>[] };
  const annotations = (layout.annotations ?? []).map((a) => {
    const bg = typeof a.bgcolor === "string" ? a.bgcolor.toUpperCase() : "";
    return swap(a, Boolean(bg) && !(bg in DARK)) as Record<string, unknown>;
  });
  const data = (fig.data as Record<string, unknown>[]).map((t) => {
    const swapped = swap(t) as Record<string, unknown>;
    if (t.type === "heatmap" && Array.isArray(t.colorscale) && (t.colorscale as [number, string][]).some(([, c]) => !(String(c).toUpperCase() in DARK))) {
      swapped.colorscale = t.colorscale;
      swapped.textfont = { ...((t.textfont as object) ?? {}), color: "#1B2620" };
    }
    return swapped;
  });
  return { ...fig, data, layout: { ...(swap({ ...layout, annotations: undefined }) as object), annotations } };
}

type PlotlyModule = {
  react: (el: HTMLElement, data: unknown[], layout: unknown, config: unknown) => Promise<unknown>;
  purge: (el: HTMLElement) => void;
};

let plotlyPromise: Promise<PlotlyModule> | null = null;
const loadPlotly = () =>
  (plotlyPromise ??= import("plotly.js-dist-min").then((m) => ((m as unknown as { default?: PlotlyModule }).default ?? m) as unknown as PlotlyModule));

/** Renders an engine-produced Plotly figure. Plotly is loaded on demand so other pages stay light. */
export function PlotlyChart({ figure: source, label, fontFamily }: { figure: PlotlyFigure; label: string; fontFamily?: string }) {
  const theme = useResolvedTheme();
  const figure = useMemo(() => (theme === "dark" ? darkFigure(source) : source), [source, theme]);
  const ref = useRef<HTMLDivElement>(null);
  const [ready, setReady] = useState(false);
  const height = Number((figure.layout as { height?: number }).height ?? 380);
  useEffect(() => {
    let cancelled = false;
    const el = ref.current;
    loadPlotly().then((Plotly) => {
      if (cancelled || !el) return;
      const layout = {
        ...figure.layout,
        autosize: true,
        font: { ...((figure.layout as { font?: object }).font ?? {}), ...(fontFamily ? { family: fontFamily } : {}) },
      };
      Plotly.react(el, figure.data, layout, {
        responsive: true,
        displaylogo: false,
        modeBarButtonsToRemove: ["lasso2d", "select2d", "toImage"],
      }).then(() => !cancelled && setReady(true));
    });
    return () => {
      cancelled = true;
      if (el) loadPlotly().then((Plotly) => Plotly.purge(el));
    };
  }, [figure, fontFamily]);
  return (
    <div className="relative w-full" style={{ minHeight: height }} dir="ltr">
      {!ready && <Skeleton className="absolute inset-0" />}
      <div ref={ref} role="img" aria-label={label} className="w-full" />
    </div>
  );
}
