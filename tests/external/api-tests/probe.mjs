import crypto from 'node:crypto';
import fs from 'node:fs';
const BASE = 'https://qualineer54.vercel.app';
const DEV = crypto.randomBytes(24).toString('hex');
const H = { 'X-Device-Token': DEV, 'Content-Type': 'application/json' };
const out = {};
const spec = await (await fetch(BASE + '/api/tools/process-capability')).json();
const ex = spec.inputs_schema.example;
const r = await (await fetch(BASE + '/api/tools/process-capability/run', { method: 'POST', headers: H, body: JSON.stringify({ source: { kind: 'manual', rows: ex.rows }, params: ex.params }) })).json();
const id = r.id;
const e1 = await fetch(`${BASE}/api/results/${id}/export?formats=png&lang=ar`, { headers: H });
out.png_err = (await e1.text()).slice(0, 600);
for (const f of ['charts_png', 'chart_png', 'png_charts', 'summary_pdf', 'report_pdf', 'tables_csv', 'tables_xlsx', 'report_docx', 'report_html', 'report_md', 'result_json']) {
  const e = await fetch(`${BASE}/api/results/${id}/export?formats=${f}&lang=ar`, { headers: H });
  const b = Buffer.from(await e.arrayBuffer());
  out[f] = `${e.status} ${e.headers.get('content-type')} ${b.length}`;
}
// zip listing
const z = await fetch(`${BASE}/api/results/${id}/export?formats=all&lang=ar`, { headers: H });
const zb = Buffer.from(await z.arrayBuffer());
fs.writeFileSync('export_all.zip', zb);
// decimal-comma single column on histogram
const F = JSON.parse(fs.readFileSync('b64.json', 'utf8'));
const h = await (await fetch(BASE + '/api/tools/histogram/run', { method: 'POST', headers: H, body: JSON.stringify({ source: { kind: 'upload', upload: { filename: 'decimal_comma.csv', content_b64: F['t16_semicolon_decimal_comma.csv'] } }, params: {} }) })).json();
out.decimal_comma_hist = JSON.stringify({ status: h.output?.status, summary: h.output?.summary, errors: h.output?.errors }).slice(0, 500);
// text in numeric on capability-like numeric tool
const txt = Buffer.from('القيمة\n10.02\n9.98\nغير مقروء\n10.01\n10.00\n9.97\n10.03\n10.01\n9.99\n10.02\n10.00\n9.98\n', 'utf8').toString('base64');
const h2 = await (await fetch(BASE + '/api/tools/histogram/run', { method: 'POST', headers: H, body: JSON.stringify({ source: { kind: 'upload', upload: { filename: 'text_in_numeric.csv', content_b64: txt } }, params: {} }) })).json();
out.text_in_numeric_hist = JSON.stringify({ status: h2.output?.status, n: h2.output?.summary?.n, errors: h2.output?.errors, warnings: h2.output?.warnings }).slice(0, 600);
// outlier
const vals = Array.from({ length: 30 }, (_, i) => ({ value: +(10 + Math.sin(i) * 0.03).toFixed(3) }));
vals[12] = { value: 1e12 };
const h3 = await (await fetch(BASE + '/api/tools/histogram/run', { method: 'POST', headers: H, body: JSON.stringify({ source: { kind: 'manual', rows: vals }, params: {} }) })).json();
out.outlier_hist = JSON.stringify({ status: h3.output?.status, summary: h3.output?.summary, insights: (h3.output?.insights || []).map((i) => i.severity + ': ' + i.text.en) }).slice(0, 700);
// unequal subgroups xbar-r
const sg = [];
let k = 0;
for (let g = 1; g <= 20; g++) { const size = g % 4 === 0 ? 3 : 5; for (let j = 0; j < size; j++) sg.push({ value: +(10 + Math.sin(k++) * 0.03).toFixed(3), subgroup: String(g) }); }
const h4 = await (await fetch(BASE + '/api/tools/control-charts-variables/run', { method: 'POST', headers: H, body: JSON.stringify({ source: { kind: 'manual', rows: sg }, params: { chart_type: 'auto' } }) })).json();
out.unequal_subgroups = JSON.stringify({ status: h4.output?.status, summary: h4.output?.summary, errors: h4.output?.errors, insights: (h4.output?.insights || []).map((i) => i.severity + ': ' + i.text.en) }).slice(0, 700);
// cold-start style timing: health 5 times
const t = [];
for (let i = 0; i < 5; i++) { const t0 = Date.now(); await fetch(BASE + '/api/health'); t.push(Date.now() - t0); }
out.health_ms = t.join(',');
// cleanup created results
for (const rid of [id, h.id, h2.id, h3.id, h4.id].filter(Boolean)) await fetch(`${BASE}/api/results/${rid}`, { method: 'DELETE', headers: H });
fs.writeFileSync('probe.json', JSON.stringify(out, null, 1));
console.log(JSON.stringify(out, null, 1));
