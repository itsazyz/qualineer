import type { CSSProperties } from "react";
import type { Locale } from "@/i18n/config";
import { Icon } from "./ui";

// The golden Pareto data set, drawn as a static SVG for the home page (no JavaScript needed).
// It animates once on load (bars grow, cumulative line draws); under reduced motion the final state shows.
const DATA: [string, string, number][] = [
  ["Scratches", "خدوش", 330],
  ["Dents", "انبعاجات", 260],
  ["Mislabels", "ملصقات خاطئة", 170],
  ["Burrs", "نتوءات", 55],
  ["Out of tolerance", "خارج التفاوت", 40],
  ["Discoloration", "تغير اللون", 30],
  ["Short shots", "حقن ناقص", 24],
  ["Flash", "زوائد", 18],
  ["Contamination", "تلوث", 14],
  ["Warpage", "التواء", 9],
];

export function ParetoPreview({ locale, title, caseText, findingLabel, caption }: { locale: Locale; title: string; caseText: string; findingLabel: string; caption: string }) {
  const total = DATA.reduce((s, d) => s + d[2], 0);
  const W = 520,
    H = 272,
    L = 38,
    R = 42,
    T = 14,
    B = 74;
  const plotW = W - L - R,
    plotH = H - T - B;
  const bw = plotW / DATA.length;
  const max = 350;
  const cumulative = DATA.map((_, i) => DATA.slice(0, i + 1).reduce((s, d) => s + d[2], 0));
  const points = cumulative.map((cum, i) => [L + bw * i + bw / 2, T + plotH - (cum / total) * plotH] as const);
  const y80 = T + plotH - 0.8 * plotH;
  return (
    <figure className="q-panel overflow-hidden">
      <div className="flex items-center justify-between gap-3 border-b border-line px-4 py-3 sm:px-5">
        <span className="flex items-center gap-2 text-[0.9375rem] font-semibold">
          <Icon name="statistical" size={18} className="text-accent" />
          {title}
        </span>
        <span className="q-tag">{locale === "ar" ? "مخطط باريتو" : "Pareto chart"}</span>
      </div>
      <div className="px-2 pt-4 sm:px-4">
        <svg viewBox={`0 0 ${W} ${H}`} className="h-auto w-full" role="img" aria-label={caption} style={{ direction: "ltr" }}>
          {[0, 100, 200, 300].map((v) => (
            <g key={v}>
              <line x1={L} x2={W - R} y1={T + plotH - (v / max) * plotH} y2={T + plotH - (v / max) * plotH} stroke="var(--q-line)" />
              <text x={L - 7} y={T + plotH - (v / max) * plotH + 4} fontSize="10.5" textAnchor="end" fill="var(--q-muted)">
                {v}
              </text>
            </g>
          ))}
          {[0, 50, 100].map((p) => (
            <text key={p} x={W - R + 6} y={T + plotH - (p / 100) * plotH + 4} fontSize="10.5" fill="var(--q-muted)">
              {p}%
            </text>
          ))}
          {DATA.map((d, i) => {
            const h = (d[2] / max) * plotH;
            const x = L + bw * i + bw * 0.14;
            return (
              <g key={d[0]}>
                <rect
                  className="q-bar"
                  style={{ "--i": i } as CSSProperties}
                  x={x}
                  y={T + plotH - h}
                  width={bw * 0.72}
                  height={h}
                  rx="2.5"
                  fill={i < 3 ? "var(--q-accent)" : "#B7C3BB"}
                />
                <text
                  x={x + bw * 0.36}
                  y={T + plotH + 11}
                  fontSize="10.5"
                  fill="var(--q-ink-2)"
                  textAnchor="end"
                  transform={`rotate(-35 ${x + bw * 0.36} ${T + plotH + 11})`}
                >
                  {locale === "ar" ? d[1] : d[0]}
                </text>
              </g>
            );
          })}
          <g className="q-limit-line">
            <line x1={L} x2={W - R} y1={y80} y2={y80} stroke="var(--q-signal)" strokeWidth="1.25" strokeDasharray="5 4" />
            <text x={W - R - 4} y={y80 - 6} fontSize="10.5" fontWeight="600" fill="var(--q-signal)" textAnchor="end">
              80%
            </text>
          </g>
          <polyline className="q-cum" pathLength={1} points={points.map((p) => p.join(",")).join(" ")} fill="none" stroke="var(--q-ink)" strokeWidth="2" strokeLinejoin="round" />
          {points.map((p, i) => (
            <circle key={i} className="q-cum-dot" style={{ "--i": i } as CSSProperties} cx={p[0]} cy={p[1]} r="3.25" fill="var(--q-surface)" stroke="var(--q-ink)" strokeWidth="1.75" />
          ))}
        </svg>
      </div>
      <figcaption className="grid gap-1 border-t border-line bg-surface-2/70 px-4 py-3 text-sm sm:px-5">
        <span className="text-muted">
          {caseText} <span className="num">(n = 950)</span>
        </span>
        <span>
          <span className="font-semibold text-accent-strong">{findingLabel}: </span>
          <span className="text-ink">{caption}</span>
        </span>
      </figcaption>
    </figure>
  );
}
