import crypto from 'node:crypto';
import fs from 'node:fs';
import { execSync } from 'node:child_process';
const BASE = 'https://qualineer54.vercel.app';
const DEV = crypto.randomBytes(24).toString('hex');
const H = { 'X-Device-Token': DEV, 'Content-Type': 'application/json' };
const b64 = (s) => Buffer.from(s, 'utf8').toString('base64');
const vals = [10.03, 9.96, 10.05, 9.97, 9.97, 10.01, 10.03, 9.98, 9.97, 10.0, 10.01, 10.0];
const cases = {
  latin_point: 'القيمة\n' + vals.map((v) => v.toFixed(2)).join('\n') + '\n',
  arabic_digits_arabic_sep: 'القيمة\n' + vals.map((v) => v.toFixed(2).replace('.', '٫').replace(/[0-9]/g, (d) => '٠١٢٣٤٥٦٧٨٩'[d])).join('\n') + '\n',
  latin_digits_arabic_sep: 'القيمة\n' + vals.map((v) => v.toFixed(2).replace('.', '٫')).join('\n') + '\n',
  semicolon_decimal_comma: 'القيمة;ملاحظة\n' + vals.map((v) => v.toFixed(2).replace('.', ',') + ';x').join('\n') + '\n',
  quoted_decimal_comma: 'القيمة\n' + vals.map((v) => '"' + v.toFixed(2).replace('.', ',') + '"').join('\n') + '\n',
  unquoted_decimal_comma: 'القيمة\n' + vals.map((v) => v.toFixed(2).replace('.', ',')).join('\n') + '\n',
};
const out = { true_mean: +(vals.reduce((a, b) => a + b, 0) / vals.length).toFixed(6) };
const ids = [];
for (const [k, s] of Object.entries(cases)) {
  const j = await (await fetch(BASE + '/api/tools/histogram/run', { method: 'POST', headers: H, body: JSON.stringify({ source: { kind: 'upload', upload: { filename: k + '.csv', content_b64: b64(s) } }, params: {} }) })).json();
  if (j.id) ids.push(j.id);
  out[k] = { status: j.output?.status, n: j.output?.summary?.n, mean: j.output?.summary?.mean, min: j.output?.summary?.min, max: j.output?.summary?.max, errors: (j.output?.errors || []).map((e) => e.code + ': ' + (e.message?.en || '')).slice(0, 2), warnings: (j.output?.warnings || []).map((w) => w.message?.en || JSON.stringify(w)).slice(0, 2) };
  await new Promise((r) => setTimeout(r, 2200));
}
// zip listing of export all
try { out.zip_listing = execSync('python3 -c "import zipfile;z=zipfile.ZipFile(\'export_all.zip\');print([ (i.filename,i.file_size) for i in z.infolist()])"').toString().slice(0, 1500); } catch (e) { out.zip_listing = String(e).slice(0, 200); }
for (const id of ids) await fetch(`${BASE}/api/results/${id}`, { method: 'DELETE', headers: H });
console.log(JSON.stringify(out, null, 1));
