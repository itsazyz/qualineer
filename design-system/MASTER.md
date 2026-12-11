# Qualineer design system (MASTER)

Global tokens and rules. Page files in `design-system/pages/` override this only where they say so.
Tokens live in `src/app/globals.css` (`:root` → `@theme inline`); components use the Tailwind names
(`bg-surface`, `text-ink-2`, `border-line` …) and the `q-*` component classes, never raw hex.

## Brief

- **Product**: bilingual (Arabic-first, full RTL) web tool that picks and runs ISO 10009:2024 quality tools
  (Pareto, control charts, FMEA, fishbone …) on the user's data and returns charts, tables and findings.
- **Profile**: B2B Service + Productivity Tool + Analytics. Must-haves: clear primary action, real results shown early,
  keyboard reachable, data export. Avoid: playful styling, AI purple/pink gradients, decorative charts, hidden errors.
- **Audience**: quality engineers and industrial-engineering students in Saudi plants; desktop at work, phone on the floor.
- **Dials**: marketing pages V5 M2 D3 · tool flow V3 M2 D6. Motion capped at 2 (results must read as trustworthy).
- **RTL level**: partial. Layout mirrors via logical properties. Charts stay left-to-right in both languages (decided once).

## Idea

Drafting paper and control limits. The brand mark is a control chart (run line between dashed UCL/LCL);
the home hero repeats that on a graph-paper field and shows a real Pareto result drawing itself once.
That is the single bold moment. Everything else is quiet, border-led and dense enough for work.

## Color (light only; `color-scheme: light`)

| Role | Token | Hex | Notes |
|---|---|---|---|
| background | `--q-bg` | #F7F8F5 | drafting paper, cool not cream |
| card | `--q-surface` | #FFFFFF | |
| sunken | `--q-surface-2` | #EFF3EF | table heads, wells |
| foreground | `--q-ink` | #13201A | 15.8:1 on bg |
| secondary text | `--q-ink-2` | #3A4740 | 9.7:1 on white |
| muted text | `--q-muted` | #5C6862 | 5.8:1 on white, 5.4:1 on bg |
| border | `--q-line` / `--q-line-strong` | #DFE4E0 / #C5CEC8 | dividers, cards |
| control border | `--q-control` | #7F8A84 | inputs, ≥3:1 on white |
| primary | `--q-accent` | #0E6B4A | conformance green, 6.5:1 with white text |
| primary hover | `--q-accent-strong` | #0A5539 | |
| primary soft | `--q-accent-soft` | #E3F1EA | selected states |
| signal | `--q-signal` | #A3500B | control limits, the 80% line; 5.7:1 on white |
| warning | `--q-warn` / soft | #8A4409 / #FDF3E6 | |
| info | `--q-info` / soft | #2B5C8F / #EAF1F8 | AI-written content, worksheets |
| destructive | `--q-danger` / soft | #B42318 / #FDF0EE | |
| deep band | `--q-deep` | #0F2A1F | footer only |

Category coding (bars and dots only, always next to the text label): statistical #2B5C8F · root cause #B4441F ·
planning #8A6A00 · strategy #4F5D75 · design & risk #9C3D54 · lean #0E6B4A · customer #0F7C86 · flow & value #8B5E3C.

Status: Runs analysis = primary green · Worksheet = info blue · Guidance only = neutral.

## Type

- IBM Plex Sans Arabic + IBM Plex Sans (same skeleton in both scripts; engineering lineage). Weights 400/500/600/700.
- Arabic root size is 106.25% (17px) so every rem-based size is ~1px larger in Arabic. Never letter-space or uppercase Arabic.
- Body 1rem, line-height 1.6 (Latin) / 1.8 (Arabic). Headings line-height 1.15 Latin / 1.4 Arabic.
- Display (home h1) `clamp(2.1rem, 1.3rem + 3vw, 3.4rem)` weight 700; page h1 `1.75–2.25rem` 600; h2 1.25–1.5rem 600.
- Labels are sentence case. No tracked caps eyebrows. Numbers use `.num` (tabular, isolated LTR).

## Space, radius, elevation

- 4/8px rhythm. Sections `clamp(3rem, 6vw, 5.5rem)` block padding. Container max 72rem, 16px gutter on phones.
- Radius by hierarchy: controls 8px · cards 12px · panels 16px · pills full.
- Borders first. One raise shadow (`--q-shadow-raise`) for hovered interactive cards and the hero panel.

## Motion

- Hover/press 150ms `cubic-bezier(.2,0,0,1)`, transform ≤1px. No scroll reveals.
- One load moment: hero Pareto bars grow and the cumulative line draws (~1.3s total). Off under reduced motion; the static SVG is the final state.

## Z-index

10 dropdown · 20 sticky header/filters · 30 mobile menu · 40 modal · 50 toast.

## Rules

- One primary action per view (home: describe the problem; tool page: run this tool; wizard: the step's submit).
- Icons: one inline SVG family (Lucide geometry, 1.75 stroke), `aria-hidden` next to text. Directional icons mirror in RTL (`rtl:-scale-x-100`).
- Focus ring 2px primary with 2px offset everywhere; `scroll-padding-top` keeps focused items clear of the sticky header.
- Never color alone: status badges carry text; errors carry text and `role="alert"`.
- AI-written text is labelled as AI and sits on the info tone.
