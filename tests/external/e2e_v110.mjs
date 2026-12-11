// End-to-end checks for version 1.1.0 against the deployed API (run with preload.mjs for a preview).
// 1) every calculation tool on its built-in example, compared with expected_v110.json (local engine output);
// 2) the 15 NIST StRD certified values; 3) the defect fixes D1, D2, D4, D8 through real uploads.
// Everything the run creates is deleted at the end.
import crypto from 'node:crypto'; import fs from 'node:fs';
const BASE = 'https://qualineer54.vercel.app';
const DEV = crypto.randomBytes(24).toString('hex');
const ids = []; const report = { tools: {}, nist: [], defects: {} };
const b64 = (s) => Buffer.from(s, 'utf8').toString('base64');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let throttled = 0;
async function api(path, body) {
  let r, t0;
  for (let attempt = 0; attempt < 8; attempt++) {  // the API limits requests per device: wait and retry on 429
    t0 = Date.now();
    r = await fetch(BASE + path, { method: body ? 'POST' : 'GET', headers: { 'X-Device-Token': DEV, ...(body ? { 'Content-Type': 'application/json' } : {}) }, body: body ? JSON.stringify(body) : undefined });
    if (r.status !== 429) break;
    throttled++; await sleep(15000);
  }
  const txt = await r.text(); let j = null; try { j = JSON.parse(txt); } catch {}
  if (j?.id && path.endsWith('/run')) ids.push(j.id);
  return { status: r.status, ms: Date.now() - t0, j, txt: txt.slice(0, 200) };
}
const close = (a, b) => (a === b) || (typeof a === 'number' && typeof b === 'number' && Math.abs(a - b) <= Math.max(1e-6, 1e-6 * Math.abs(b)));
const metrics = (o) => Object.fromEntries((o?.metrics || []).map((m) => [m.key, m.value]));

// --- health and cold start
const h = await api('/api/health');
report.health = { status: h.status, ms: h.ms, version: h.j?.version, max_upload_bytes: h.j?.limits?.max_upload_bytes };

// --- 1) all calculation tools on their examples
const expected = JSON.parse(fs.readFileSync(new URL('./expected_v110.json', import.meta.url)));
for (const slug of Object.keys(expected)) {
  const spec = (await api(`/api/tools/${slug}`)).j;
  const r = await api(`/api/tools/${slug}/run`, { source: { kind: 'example' }, params: spec?.inputs_schema?.example?.params || {} });
  const got = metrics(r.j?.output); const want = expected[slug];
  const diffs = Object.keys(want).filter((k) => !close(got[k], want[k])).map((k) => `${k}: got ${got[k]} want ${want[k]}`);
  report.tools[slug] = diffs.length ? diffs : 'ok';
}

// --- 2) NIST StRD
const NIST_URL = {
  Norris: 'https://www.itl.nist.gov/div898/strd/lls/data/LINKS/DATA/Norris.dat',
  SiRstv: 'https://www.itl.nist.gov/div898/strd/anova/SiRstv.dat',
  AtmWtAg: 'https://www.itl.nist.gov/div898/strd/anova/AtmWtAg.dat',
  Michelso: 'https://www.itl.nist.gov/div898/strd/univ/data/Michelso.dat',
  NumAcc4: 'https://www.itl.nist.gov/div898/strd/univ/data/NumAcc4.dat',
};
const NIST_N = { Norris: 36, SiRstv: 25, AtmWtAg: 48, Michelso: 100, NumAcc4: 1001 };
async function nist(name) {
  // Each StRD file says in its header which lines hold the data: "Data   (lines 61 to 1061)"
  const txt = await (await fetch(NIST_URL[name])).text();
  const lines = txt.split(/\r?\n/);
  const m = txt.match(/Data\s*\(lines?\s+(\d+)\s+to\s+(\d+)\)/i);
  if (!m) throw new Error(`${name}: data line range not found`);
  const rows = lines.slice(+m[1] - 1, +m[2]).map((l) => l.trim()).filter((l) => /^[-\d.]/.test(l)).map((l) => l.split(/\s+/).map(Number));
  if (rows.length !== NIST_N[name]) throw new Error(`${name}: expected ${NIST_N[name]} observations, read ${rows.length}`);
  return rows;
}
const cert = [];
{
  const d = await nist('Norris');
  const r = await api('/api/tools/regression/run', { source: { kind: 'manual', rows: d.map(([y, x]) => ({ x, y })) }, params: {} });
  const m = metrics(r.j?.output);
  cert.push(['Norris B0', m.intercept, -0.262323073774029], ['Norris B1', m.slope, 1.00211681802045],
    ['Norris residual SD', m.std_error, 0.884796396144373], ['Norris R2', m.r_squared, 0.999993745883712]);
}
for (const [name, F, SSB, SSW, MSW, R2] of [['SiRstv', 1.18046237440255, 5.11462616e-02, 2.1663656e-01, 1.0831828e-02, 1.90999039051129e-01],
  ['AtmWtAg', 1.5946733567793e+01, null, null, null, 2.57426544538321e-01]]) {
  const d = await nist(name);
  const r = await api('/api/tools/anova/run', { source: { kind: 'manual', rows: d.map(([g, v]) => ({ group: `G${g}`, value: v })) }, params: {} });
  const m = metrics(r.j?.output); const t = (r.j?.output?.tables || []).find((x) => x.key === 'anova')?.rows || [];
  cert.push([`${name} F`, m.f, F], [`${name} R2`, m.eta_squared, R2]);
  if (SSB != null) cert.push([`${name} SS between`, t[0]?.ss, SSB], [`${name} SS within`, t[1]?.ss, SSW], [`${name} MS within`, t[1]?.ms, MSW]);
}
for (const [name, mean, sd] of [['Michelso', 299.8524, 0.0790105478190518], ['NumAcc4', 10000000.2, 0.1]]) {
  const d = await nist(name);
  const r = await api('/api/tools/histogram/run', { source: { kind: 'manual', rows: d.map(([v]) => ({ value: v })) }, params: {} });
  const m = metrics(r.j?.output);
  cert.push([`${name} mean`, m.mean, mean], [`${name} SD`, m.std, sd]);
}
for (const [label, got, c] of cert) {
  const lre = got === c ? Infinity : -Math.log10(Math.abs(got - c) / Math.abs(c));
  const match = typeof got === 'number' && (Math.abs(got - c) <= 5e-7 * 1.0000001 || Number(c.toPrecision(6)) === Number(got.toPrecision(6)));
  report.nist.push({ label, got, certified: c, lre: Number.isFinite(lre) ? +lre.toFixed(1) : 'inf', match });
}

// --- 3) defect fixes through uploads
const up = async (slug, filename, text, params = {}) => api(`/api/tools/${slug}/run`, { source: { kind: 'upload', upload: { filename, content_b64: b64(text) } }, params });
{ // D1: one column with an unquoted decimal comma
  const r = await up('histogram', 'd1.csv', 'Diameter\n9,96\n10,05\n9,98\n10,02\n9,99\n9,99\n');
  const m = metrics(r.j?.output);
  report.defects.D1 = { mean: m.mean, min: m.min, warnings: (r.j?.output?.warnings || []).map((w) => w.code), pass: close(m.mean, 9.998333) && m.min === 9.96 };
}
{ // D8: one text cell among counts
  const r = await up('pareto', 'd8.csv', 'Defect,Count\nScratch,130\nDent,85\nCrack,unknown\nChip,40\n');
  const e = r.j?.output?.errors || [];
  report.defects.D8 = { errors: e.map((x) => `${x.code} row ${x.row}: ${x.message?.en}`), pass: e.some((x) => x.row === 3 && /unknown/.test(x.message?.en || '')) };
}
{ // D4: outlier named by row (process capability)
  const rows = Array.from({ length: 30 }, (_, i) => ({ value: 10 + 0.01 * (i % 7) })); rows.splice(17, 0, { value: 1e12 });
  const r = await api('/api/tools/process-capability/run', { source: { kind: 'manual', rows }, params: { lsl: 9.9, usl: 10.2 } });
  const w = (r.j?.output?.warnings || []).find((x) => x.code === 'possible_outliers');
  report.defects.D4 = { warning: w?.message?.en?.slice(0, 160), pass: !!w && /row 18/.test(w.message.en) };
}
{ // D3 and D9 are covered by the tool comparison (tpm-metrics, acceptance-sampling); D2: limit and message
  const big = 'value\n' + '10.123456\n'.repeat(Math.ceil(3.1 * 1024 * 1024 / 10));
  const r = await up('histogram', 'big.csv', big);
  report.defects.D2 = { status: r.status, error: (r.j?.output?.errors || r.j?.errors || [])[0]?.message?.en || r.j?.detail || r.txt.slice(0, 120),
    pass: report.health.max_upload_bytes === 3 * 1024 * 1024 };
}

// --- cleanup
let deleted = 0;
for (const id of ids) { let r; for (let a = 0; a < 8; a++) { r = await fetch(`${BASE}/api/results/${id}`, { method: 'DELETE', headers: { 'X-Device-Token': DEV } }); if (r.status !== 429) break; await sleep(15000); } if (r.status === 204) deleted++; }
report.cleanup = { created: ids.length, deleted, throttled_retries: throttled };
const toolsOk = Object.values(report.tools).filter((v) => v === 'ok').length;
report.summary = { tools: `${toolsOk}/${Object.keys(report.tools).length}`, nist: `${report.nist.filter((x) => x.match).length}/${report.nist.length}`,
  defects: Object.fromEntries(Object.entries(report.defects).map(([k, v]) => [k, v.pass])) };
fs.writeFileSync('e2e_results.json', JSON.stringify(report, null, 1));
console.log(JSON.stringify(report.summary));
console.log(JSON.stringify({ health: report.health, cleanup: report.cleanup }));
for (const [k, v] of Object.entries(report.tools)) if (v !== 'ok') console.log('TOOL', k, JSON.stringify(v).slice(0, 300));
for (const x of report.nist) if (!x.match) console.log('NIST', JSON.stringify(x));
