# Qualineer

Bilingual (English / Arabic, full RTL) web app for quality engineers. Describe a problem — or pick a tool — and Qualineer
recommends one of the 54 quality tools of ISO 10009:2024, reads your data (CSV, TSV, Excel, JSON, paste or manual entry),
runs the analysis and returns charts, tables and findings you can export as PNG, SVG, PDF, CSV, TSV, Excel, JSON, HTML,
Markdown and Word.

* **Frontend:** Next.js 16 (App Router, TypeScript, Tailwind CSS v4), Plotly for interactive charts.
* **Backend:** Python FastAPI, SQLAlchemy (SQLite locally, Postgres via `DATABASE_URL`), NumPy + SciPy engines,
  matplotlib / openpyxl / python-docx / fpdf2 exports.
* **Tools:** 35 calculation engines, 15 worksheets, 4 guidance-only — see [docs/TOOLS_STATUS.md](docs/TOOLS_STATUS.md).

## Requirements

* Node.js 20+ (tested with 24) and npm
* Python 3.11+ (tested with 3.12)

## Run locally

```bash
npm install
```

```bash
npm run setup:api
```

`setup:api` creates `backend/.venv` and installs `requirements.txt` plus the test tools. If your Python is not on `PATH`
as `python`/`python3`, set `PYTHON` to its path first.

Start the API (port 43155) and the web app (port 43154) in two terminals:

```bash
npm run dev:api
```

```bash
npm run dev
```

Open http://localhost:43154 — you are redirected to `/en` or `/ar` based on your browser language.
The API documentation is at http://localhost:43155/api/docs.

Optional configuration: copy `backend/.env.example` to `backend/.env` and `.env.example` to `.env.local`.

## Demo path

1. Home → **Describe my problem**.
2. Enter: *“Too many defects on the paint line: scratches, dents, mislabels. Which defect types should we fix first?”* →
   **Get a recommendation**. Pareto chart is the best fit, with alternatives and reasons.
3. **Use Pareto chart** → upload a CSV such as:

   ```csv
   Defect type,Count
   Scratches,330
   Dents,260
   Mislabels,170
   Burrs,55
   Dimensional out of tolerance,40
   Discoloration,30
   Short shots,24
   Flash,18
   Contamination,14
   Warpage,9
   ```

   (or download the template, or choose **Use example data**). Columns are matched automatically; **Check my data** shows
   how it was read.
4. **Run analysis** → 10 categories, total 950, vital few 3 (Scratches, Dents, Mislabels = 80.0%), top share 34.7%.
5. **Download** → pick formats or **Download everything** (ZIP with `manifest.json` and SHA-256 checksums).

Switch language at any step with the header toggle; your data stays in place.

## Tests

```bash
npm run test:api
```

Runs `backend/tests` (pytest): the Pareto golden test against the independent reference in `backend/scripts/pareto_reference.py`
(through the engine, and through CSV / TSV / semicolon / BOM / XLSX / JSON / quoted-line uploads), parser edge cases (empty,
header-only, duplicates, negatives, non-numeric, Arabic names and digits, thousands separators), every tool's example,
hand-checked engine values, and the full API flow including exports and ownership.

Frontend checks:

```bash
npm run typecheck
```

```bash
npm run lint
```

## Regenerating derived files

* `npm run catalog` — rewrites `src/data/catalog.json` (used by the static catalog and tool pages) from `backend/app/catalog.py`
  and the engine specs. Run it after changing a tool.
* `python backend/scripts/tools_status.py` (with the venv's Python) — rewrites `docs/TOOLS_STATUS.md`.

## Optional AI assistance

Set in `backend/.env`:

```
AI_ENABLED=true
ANTHROPIC_API_KEY=sk-ant-…
ANTHROPIC_MODEL=claude-haiku-5-5      # lowest cost; claude-opus-5-5 for the strongest model
# or Mistral instead:
# AI_PROVIDER=mistral
# MISTRAL_API_KEY=…
```

The key stays on the server. The assistant restates the problem, suggests a tool, maps columns and extracts values that are
literally in the description, and words a summary of computed results — it never calculates, and every number it writes is
checked against the engine output. Prompts live in [`prompts/`](prompts). With AI off or failing, everything works as before.

## Deploy on Vercel

The repository follows Vercel's Next.js + FastAPI layout: `vercel.json` sends `/api/*` to `api/index.py`.

1. Import the repository in Vercel (framework: Next.js).
2. Set `DATABASE_URL` (Postgres — SQLite on Vercel lives in ephemeral `/tmp`), `QUALINEER_SECRET_KEY`, `CORS_ORIGINS`,
   `NEXT_PUBLIC_SITE_URL` and, if wanted, the AI variables.
3. Deploy.

If the Python bundle exceeds Vercel's function size limit (NumPy + SciPy + matplotlib are large), run the API on any
container host (`uvicorn app.main:app --host 0.0.0.0 --port 8000` from `backend/`) and set `QUALINEER_API_URL` on the web project.

## Documentation

* [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — structure, data model, engine contract, security, AI pipeline, assumptions
* [docs/DESIGN.md](docs/DESIGN.md) — tokens, typography, layout, RTL, accessibility
* [docs/TOOLS_STATUS.md](docs/TOOLS_STATUS.md) — status and outputs of all 54 tools

## Data files Qualineer can read

| Format | Notes |
|---|---|
| CSV / TXT | comma, semicolon or tab separated; UTF-8 (with or without BOM), UTF-16 or Windows Arabic |
| TSV | tab separated |
| Excel `.xlsx` | every worksheet is read; see below |
| JSON | a list of records, `{"rows": [...]}`, or `{"columns": [...], "data": [[...]]}` |

* Up to 5 MB, one row per record, column names in the first row (files without a header row are detected too).
* Numbers may use thousands separators, a decimal comma or Arabic digits (`1,330`, `1.330,5`, `١٣٣٠`), and may carry a
  unit or currency (`330 pcs`, `٣٣٠ قطعة`, `SAR 1,200`, `12.5mm`).
* Report titles and "prepared by" lines above the table are skipped (and kept as notes), empty columns are dropped (a table
  may start in any column), and "Total" / "الإجمالي" rows are left out so they are not counted twice.
* Data written in the problem description is read without the AI: a pasted table, label/number lists
  (`scratches 330, dents 260` · `خدوش: ٣٣٠، انبعاجات: ٢٦٠`) or a run of five or more measurements. It is loaded into the
  data step as `description.csv` for the user to check.
* Column names do not need to match exactly: the app suggests a mapping and the user can change it. A number column is
  never matched to a text column.
* Each tool page offers a CSV and an Excel template with the exact columns it needs.

**Excel workbooks with several sheets.** Each worksheet is classified as *data* (has numeric columns), *text* (lists such
as ideas or steps) or *description* (e.g. `Read Me`, instructions, notes). For the chosen tool, the sheet whose columns fit
best is used; description sheets are never calculated but are shown as context and passed to the AI assistant. The user can
pick another sheet; if it lacks the data a tool needs, one clear message says which sheets do have it.
