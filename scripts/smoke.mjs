// End-to-end check of a running Qualineer deployment, through files like a real user:
// for every tool, download its CSV and Excel templates, upload them, run the analysis and export every format.
// Usage: node scripts/smoke.mjs https://qualineer-five.vercel.app   (defaults to http://localhost:43154)
import { randomBytes } from "node:crypto";

const BASE = (process.argv[2] ?? "http://localhost:43154").replace(/\/$/, "");
const DEVICE = randomBytes(24).toString("hex");
const PACE_MS = Number(process.env.SMOKE_PACE_MS ?? 2100); // stay under the per-minute limit for heavy endpoints
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function call(path, { method = "GET", body, heavy = false, raw = false } = {}) {
  if (heavy) await sleep(PACE_MS);
  for (let attempt = 0; attempt < 4; attempt++) {
    const res = await fetch(BASE + path, {
      method,
      headers: { "X-Device-Token": DEVICE, ...(body ? { "Content-Type": "application/json" } : {}) },
      body: body ? JSON.stringify(body) : undefined,
    });
    if (res.status === 429) {
      await sleep(15000);
      continue;
    }
    if (raw) return res;
    const text = await res.text();
    try {
      return { status: res.status, json: JSON.parse(text) };
    } catch {
      return { status: res.status, json: null, text };
    }
  }
  throw new Error(`rate limited on ${path}`);
}

const b64 = (buf) => Buffer.from(buf).toString("base64");
const problems = [];
const ok = [];

const tools = (await call("/api/tools")).json.items;
console.log(`${BASE}: ${tools.length} tools`);

for (const t of tools) {
  const detail = (await call(`/api/tools/${t.slug}`)).json;
  const params = detail.inputs_schema.example.params;
  const label = `${String(t.number).padStart(2, "0")} ${t.slug}`;
  if (t.status !== "working") {
    const r = await call(`/api/tools/${t.slug}/run`, { method: "POST", body: { source: { kind: "manual", rows: [] } }, heavy: true });
    r.json?.status === "guidance_only" ? ok.push(`${label}: guidance shown`) : problems.push(`${label}: guidance run ${r.status}`);
    continue;
  }
  const notes = [];
  if (detail.inputs_schema.columns.length) {
    for (const fmt of ["csv", "xlsx"]) {
      const tpl = await call(`/api/tools/${t.slug}/template?format=${fmt}&lang=${fmt === "xlsx" ? "ar" : "en"}`, { raw: true });
      const upload = { filename: `${t.slug}.${fmt}`, content_b64: b64(await tpl.arrayBuffer()) };
      const run = await call(`/api/tools/${t.slug}/run`, { method: "POST", body: { source: { kind: "upload", upload }, params }, heavy: true });
      if (run.json?.status !== "success") problems.push(`${label}: ${fmt} upload → ${run.json?.status ?? run.status} ${JSON.stringify(run.json?.output?.errors?.[0]?.message?.en ?? "")}`);
      else notes.push(`${fmt} ✓`);
    }
  }
  const ex = await call(`/api/tools/${t.slug}/run`, { method: "POST", body: { source: { kind: "example" }, params }, heavy: true });
  if (ex.json?.status !== "success") {
    problems.push(`${label}: example → ${ex.json?.status}`);
    continue;
  }
  const zip = await call(`/api/results/${ex.json.id}/export?formats=all&lang=ar`, { raw: true, heavy: true });
  const bytes = (await zip.arrayBuffer()).byteLength;
  zip.ok && bytes > 1000 ? notes.push(`export ${Math.round(bytes / 1024)} KB ✓`) : problems.push(`${label}: export ${zip.status}`);
  ok.push(`${label}: ${notes.join(", ")}`);
  console.log(ok.at(-1));
}

console.log(`\n${ok.length} tools passed, ${problems.length} problem(s)`);
for (const p of problems) console.log("  ✗ " + p);
process.exit(problems.length ? 1 : 0);
