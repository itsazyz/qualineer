// Runs each calculation tool on its built-in example via the public API and saves
// inputs + outputs to runs.json. Results are deleted from the server afterwards (see the end).
// Usage: node run_examples.mjs   (Node 18+)
import crypto from 'node:crypto'; import fs from 'node:fs';
const BASE = 'https://qualineer54.vercel.app'; const DEV = crypto.randomBytes(24).toString('hex');
const SLUGS = ['checksheets','scatter','box-plot','hypothesis-testing','run-chart','histogram','interrelationship','tree','matrix',
 'prioritization-matrix','benchmarking','voc-surveys','kano','fta','eta','risk-matrix','dfmea','qfd','5s','vsm',
 'visual-management-kanban','smed','kaizen-gemba','spaghetti-diagram'];
const out = {}; const ids = [];
for (const s of SLUGS) {
  const spec = await (await fetch(`${BASE}/api/tools/${s}`, { headers: { 'X-Device-Token': DEV } })).json();
  const params = spec.inputs_schema?.example?.params || {};
  const r = await fetch(`${BASE}/api/tools/${s}/run`, { method: 'POST', headers: { 'X-Device-Token': DEV, 'Content-Type': 'application/json' },
    body: JSON.stringify({ source: { kind: 'example' }, params }) });
  const j = await r.json(); if (j.id) ids.push(j.id);
  const o = j.output || {};
  out[s] = { st: j.status, p: j.input_parsed?.params, rows: j.input_parsed?.rows,
    m: Object.fromEntries((o.metrics || []).map(x => [x.key, x.value])), t: Object.fromEntries((o.tables || []).map(x => [x.key, x.rows])) };
  console.log(s, j.status);
}
fs.writeFileSync('export.json', JSON.stringify(out));
for (const id of ids) await fetch(`${BASE}/api/results/${id}`, { method: 'DELETE', headers: { 'X-Device-Token': DEV } });
console.log('saved export.json, deleted', ids.length, 'results');
