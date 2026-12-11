import crypto from 'node:crypto';
import fs from 'node:fs';
const BASE = 'https://qualineer54.vercel.app';
const DEV = crypto.randomBytes(24).toString('hex');
const DEV2 = crypto.randomBytes(24).toString('hex');
const F = JSON.parse(fs.readFileSync('b64.json', 'utf8'));
const R = {};
const created = { results: [], cases: [] };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const save = () => fs.writeFileSync('results.json', JSON.stringify(R, null, 1));
const log = (...a) => console.log(new Date().toISOString().slice(11, 19), ...a);

async function call(path, { method = 'GET', body, dev = DEV, raw = false, retry = true } = {}) {
  for (let a = 0; a < 5; a++) {
    const t0 = Date.now();
    let r;
    try {
      r = await fetch(BASE + path, {
        method,
        headers: { ...(dev ? { 'X-Device-Token': dev } : {}), ...(body !== undefined ? { 'Content-Type': 'application/json' } : {}) },
        body: body !== undefined ? (typeof body === 'string' ? body : JSON.stringify(body)) : undefined,
      });
    } catch (e) {
      return { status: 'NETERR', ms: Date.now() - t0, err: String(e) };
    }
    const ms = Date.now() - t0;
    if (r.status === 429 && retry) { await sleep(15000); continue; }
    if (raw) {
      const buf = Buffer.from(await r.arrayBuffer());
      return { status: r.status, ms, ct: r.headers.get('content-type'), size: buf.length, head: buf.slice(0, 4).toString('hex') };
    }
    const txt = await r.text();
    let j = null;
    try { j = JSON.parse(txt); } catch {}
    if (j && j.id && path.includes('/run') && method === 'POST') created.results.push({ id: j.id, dev });
    return { status: r.status, ms, j, txt: txt.slice(0, 300) };
  }
  return { status: 429, ms: 0 };
}
const b64s = (s) => Buffer.from(s, 'utf8').toString('base64');
const errs = (o) => (o?.errors || []).map((e) => `${e.code || ''}${e.row != null ? ' row ' + e.row : ''}${e.column ? ' col ' + e.column : ''}: ${e.message?.en || JSON.stringify(e.message)}`).slice(0, 3);
const warns = (o) => (o?.warnings || []).map((w) => (w.message?.en || w.en || JSON.stringify(w)).slice(0, 160)).slice(0, 3);

// ---------------- A. robustness ----------------
async function robustness() {
  const files = { ...F };
  delete files['t20_corrupt.xlsx'];
  files['t01_empty.csv'] = '';
  files['t02_report.pdf'] = b64s('%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF');
  files['t20_corrupt.xlsx'] = crypto.randomBytes(3000).toString('base64');
  let rows = 'نوع العيب,العدد\n';
  for (let i = 0; i < 20001; i++) rows += `cat${i % 10},1\n`;
  files['t21_rows_20001.csv'] = b64s(rows);
  const out = {};
  for (const [name, content] of Object.entries(files)) {
    const body = { source: { kind: 'upload', upload: { filename: name, content_b64: content } }, params: {} };
    const r = await call('/api/tools/pareto/run', { method: 'POST', body });
    const o = r.j?.output;
    const p = await call('/api/parse/pareto', { method: 'POST', body: { upload: { filename: name, content_b64: content } } });
    out[name] = {
      http: r.status, ms: r.ms, out: o?.status, total: o?.summary?.total,
      cats: (o?.tables?.[0]?.rows || []).map((x) => `${x.category}:${x.count}`).join(' | '),
      errors: errs(o), detail: r.j?.detail ? JSON.stringify(r.j.detail).slice(0, 250) : undefined,
      parse_http: p.status, parse_notes: (p.j?.notes || p.j?.profile?.notes || []).slice(0, 4),
      parse_sheet: p.j?.sheet || p.j?.profile?.sheet, parse_sheets: (p.j?.sheets || p.j?.profile?.sheets || []).map((s) => s.name || s).slice(0, 5),
      parse_detail: p.j?.detail ? JSON.stringify(p.j.detail).slice(0, 250) : undefined,
      parse_keys: p.j ? Object.keys(p.j).slice(0, 15) : null,
    };
    log('robust', name, out[name].http, out[name].out, out[name].total);
    await sleep(2200);
  }
  // multisheet with explicit sheet
  const r2 = await call('/api/tools/pareto/run', { method: 'POST', body: { source: { kind: 'upload', upload: { filename: 't14_multisheet.xlsx', content_b64: F['t14_multisheet.xlsx'] }, sheet: 'سجل العيوب' }, params: {} } });
  out['t14_multisheet.xlsx + sheet'] = { http: r2.status, out: r2.j?.output?.status, total: r2.j?.output?.summary?.total, cats: (r2.j?.output?.tables?.[0]?.rows || []).map((x) => `${x.category}:${x.count}`).join(' | '), errors: errs(r2.j?.output) };
  R.robustness = out; save();
}

// ---------------- A2. upload size limit ----------------
async function sizes() {
  const out = {};
  for (const mb of [1.0, 2.0, 3.0, 3.3, 3.6, 4.0, 4.9]) {
    const target = Math.round(mb * 1024 * 1024);
    const nrows = 15000;
    const pad = 'x'.repeat(Math.max(1, Math.floor(target / nrows) - 12));
    let s = 'value,note\n';
    for (let i = 0; i < nrows; i++) s += `${(10 + Math.sin(i) * 0.05).toFixed(4)},${pad}\n`;
    const content = b64s(s);
    const r = await call('/api/tools/histogram/run', { method: 'POST', body: { source: { kind: 'upload', upload: { filename: `size_${mb}MB.csv`, content_b64: content } }, params: {} } });
    out[`${mb}MB`] = { file_bytes: Buffer.byteLength(s), request_bytes: content.length + 200, http: r.status, ms: r.ms, out: r.j?.output?.status, n: r.j?.output?.summary?.n, errors: errs(r.j?.output), detail: r.j?.detail ? JSON.stringify(r.j.detail).slice(0, 200) : undefined, txt: r.j ? undefined : r.txt?.slice(0, 160) };
    log('size', mb, r.status);
    await sleep(2500);
  }
  R.sizes = out; save();
}

// ---------------- B. security ----------------
async function security() {
  const spec = (await call('/api/tools/pareto')).j;
  const ex = spec.inputs_schema.example;
  const r = await call('/api/tools/pareto/run', { method: 'POST', body: { source: { kind: 'manual', rows: ex.rows }, params: ex.params || {} } });
  const id = r.j.id;
  const own = await call('/api/results/' + id);
  const other = await call('/api/results/' + id, { dev: DEV2 });
  const none = await call('/api/results/' + id, { dev: null });
  const otherDel = await call('/api/results/' + id, { method: 'DELETE', dev: DEV2 });
  const stillThere = await call('/api/results/' + id);
  const otherExport = await call('/api/results/' + id + '/export?formats=csv', { dev: DEV2, raw: true });
  const c = await call('/api/cases', { method: 'POST', body: { problem_description: 'security probe case', language: 'en' } });
  if (c.j?.id) created.cases.push(c.j.id);
  const listOther = await call('/api/cases', { dev: DEV2 });
  const caseOther = await call('/api/cases/' + c.j?.id, { dev: DEV2 });
  R.security = {
    own_read: own.status, other_device_read: other.status, other_detail: other.txt?.slice(0, 150), no_token_read: none.status,
    other_device_delete: otherDel.status, owner_still_reads_after: stillThere.status, other_device_export: otherExport.status,
    other_device_case_list_count: Array.isArray(listOther.j) ? listOther.j.length : (listOther.j?.items?.length ?? listOther.status),
    other_device_case_read: caseOther.status,
  };
  R._security_result_id = id; save();
  log('security', JSON.stringify(R.security));
}

// ---------------- C. export ----------------
async function exportTest() {
  const spec = (await call('/api/tools/process-capability')).j;
  const ex = spec.inputs_schema.example;
  const r = await call('/api/tools/process-capability/run', { method: 'POST', body: { source: { kind: 'manual', rows: ex.rows }, params: ex.params } });
  const id = r.j.id;
  const out = {};
  for (const f of ['all', 'png', 'svg', 'pdf', 'csv', 'tsv', 'xlsx', 'json', 'html', 'md', 'docx']) {
    const e = await call(`/api/results/${id}/export?formats=${f}&lang=ar`, { raw: true });
    out[f] = { http: e.status, ct: e.ct, kb: Math.round(e.size / 1024), ms: e.ms, magic: e.head };
    await sleep(1500);
  }
  // large result export
  const big = [];
  for (let i = 0; i < 20000; i++) big.push({ value: +(10 + Math.sin(i * 1.7) * 0.05 + Math.cos(i * 0.31) * 0.02).toFixed(4) });
  const rb = await call('/api/tools/control-charts-variables/run', { method: 'POST', body: { source: { kind: 'manual', rows: big }, params: { subgroup_size: 1 } } });
  out.big_run = { http: rb.status, ms: rb.ms, out: rb.j?.output?.status, errors: errs(rb.j?.output), detail: rb.j?.detail ? JSON.stringify(rb.j.detail).slice(0, 200) : undefined, txt: rb.j ? undefined : rb.txt };
  if (rb.j?.id) {
    const eb = await call(`/api/results/${rb.j.id}/export?formats=all&lang=ar`, { raw: true });
    out.big_export_all = { http: eb.status, ct: eb.ct, kb: Math.round(eb.size / 1024), ms: eb.ms };
  }
  R.export = out; save();
  log('export done');
}

// ---------------- D. concurrency ----------------
async function load() {
  const spec = (await call('/api/tools/pareto')).j;
  const ex = spec.inputs_schema.example;
  const out = {};
  for (const n of [10, 20]) {
    const t0 = Date.now();
    const rs = await Promise.all(Array.from({ length: n }, () => call('/api/tools/pareto/run', { method: 'POST', retry: false, body: { source: { kind: 'manual', rows: ex.rows }, params: {} } })));
    const ok = rs.filter((x) => x.status === 200).map((x) => x.ms).sort((a, b) => a - b);
    const st = {};
    rs.forEach((x) => (st[x.status] = (st[x.status] || 0) + 1));
    out[`parallel_${n}`] = { wall_ms: Date.now() - t0, statuses: st, ok_ms_min: ok[0], ok_ms_p50: ok[Math.floor(ok.length / 2)], ok_ms_p95: ok[Math.min(ok.length - 1, Math.ceil(ok.length * 0.95) - 1)], ok_ms_max: ok[ok.length - 1] };
    log('load', n, JSON.stringify(out[`parallel_${n}`]));
    await sleep(65000);
  }
  R.load = out; save();
}

// ---------------- E/F. recommender ----------------
const PROBLEMS = [
  ['ar', 'عندنا عيوب كثيرة في خط التعبئة بأنواع مختلفة، نبي نعرف أي نوع نعالجه أول', ['pareto']],
  ['ar', 'نقيس قطر عمود كل ساعة بخمس قطع، ونبي نعرف هل العملية مستقرة أو فيها تغير غير طبيعي', ['control-charts-variables', 'run-chart']],
  ['ar', 'العميل يطلب أن يكون الطول بين 49.8 و50.2 مم، هل خطنا قادر يلتزم بهذا التفاوت؟', ['process-capability']],
  ['ar', 'عندنا ثلاث ماكينات تنتج نفس القطعة، ونبي نعرف هل متوسط الوزن يختلف بينها', ['anova', 'box-plot', 'hypothesis-testing']],
  ['ar', 'نشك أن درجة حرارة القالب تؤثر على سماكة المنتج، نبي نشوف العلاقة بينهم ونتنبأ بالسماكة', ['regression', 'scatter']],
  ['ar', 'نستلم شحنات من المورد كل أسبوع ونبي خطة فحص بعينة تقرر نقبل الشحنة أو نرفضها', ['acceptance-sampling']],
  ['ar', 'نبي نجرب تأثير ثلاثة عوامل (الحرارة والضغط والزمن) على قوة اللحام بأقل عدد من التجارب', ['doe']],
  ['ar', 'نسبة القطع المعيبة اليومية تتغير، ونبي نراقبها على خريطة لها حدود', ['control-charts-attributes']],
  ['en', 'Operators record defects by type on paper every shift; we need a simple structured way to tally them.', ['checksheets']],
  ['en', "Did the new supplier's material change the average tensile strength compared with the old supplier?", ['hypothesis-testing', 'box-plot', 'anova']],
  ['ar', 'يتكرر تسريب الزيت من المضخة، ونبي نوصل للسبب الجذري بسؤال لماذا أكثر من مرة', ['5-whys', 'fishbone']],
  ['ar', 'الفريق عنده أسباب محتملة كثيرة لتشقق المنتج، ويبي يصنفها حسب الإنسان والآلة والمواد والطريقة', ['fishbone']],
  ['ar', 'عندنا شكوى عميل كبيرة ونحتاج منهجية فريق كاملة من الاحتواء إلى منع التكرار', ['8d']],
  ['ar', 'عندنا مشاكل كثيرة مترابطة، ونبي نعرف أي مشكلة هي المحرك الأساسي اللي يسبب البقية', ['interrelationship']],
  ['en', 'Why does the conveyor keep jamming? We want to drill down from the symptom to the root cause step by step.', ['5-whys', 'fishbone', 'fta']],
  ['ar', 'نسبة المرتجعات زادت فجأة هذا الشهر، ونبي نحلل كل الأسباب المحتملة مع الفريق', ['fishbone', '5-whys', 'pareto']],
  ['ar', 'جمعنا ملاحظات كثيرة من الموظفين ونبي نجمعها في مجموعات متشابهة', ['affinity']],
  ['ar', 'عندنا خمسة مشاريع تحسين وميزانية محدودة، ونبي نرتبها حسب معايير لها أوزان', ['prioritization-matrix']],
  ['ar', 'مشروع نقل خط إنتاج فيه أنشطة متتابعة، ونبي نعرف أقل مدة ممكنة والأنشطة الحرجة', ['arrow-diagram']],
  ['ar', 'نبي نحدد لكل خاصية حرجة في المنتج طريقة الفحص وتكراره وخطة التصرف إذا طلعت خارج المواصفة', ['control-plan']],
  ['ar', 'نبي نطلع أفكار كثيرة من الفريق لتقليل الهدر في جلسة وحدة', ['brainstorming', 'brainwriting-635', 'six-thinking-hats']],
  ['ar', 'نبي نقسم هدف تقليل العيوب 30% إلى أهداف فرعية ثم إلى إجراءات محددة', ['tree']],
  ['ar', 'نبي نحلل نقاط قوة وضعف قسم الجودة والفرص والتهديدات قبل الخطة السنوية', ['swot']],
  ['ar', 'نبي نعرف كيف تؤثر العوامل السياسية والاقتصادية والقانونية على توسع المصنع', ['pestle']],
  ['ar', 'نبي نقارن معدل العيوب وزمن التسليم عندنا مع أفضل شركة في القطاع', ['benchmarking']],
  ['ar', 'قبل دخول سوق جديد نبي نفهم قوة المنافسين والموردين والعملاء والبدائل', ['porter-five-forces']],
  ['en', 'How do external factors like new regulations and economic conditions affect our quality strategy?', ['pestle', 'swot']],
  ['ar', 'نبي نعرف وين نقف مقارنة بالمعدلات العالمية للفعالية الشاملة للمعدات', ['benchmarking', 'tpm-metrics']],
  ['ar', 'وزعنا استبيان رضا على العملاء بمقياس من 1 إلى 5 ونبي نحلل النتائج', ['voc-surveys']],
  ['ar', 'نبي نعرف أي ميزات المنتج أساسية وأيها تسعد العميل إذا وُجدت', ['kano']],
  ['ar', 'نبي نحول متطلبات العميل إلى خصائص فنية قابلة للقياس في التصميم', ['qfd']],
  ['ar', 'العملاء يشتكون من التغليف، ونبي نجمع صوتهم ونحدد أهم المتطلبات', ['voc-surveys', 'kano']],
  ['en', 'We have survey ratings from 200 customers on five service questions; which areas score lowest?', ['voc-surveys']],
  ['en', 'Which product features are must-haves versus delighters for our customers?', ['kano']],
  ['ar', 'قبل إطلاق تصميم جديد نبي نحدد أنماط الفشل المحتملة ونرتبها بالشدة والتكرار والاكتشاف', ['dfmea']],
  ['ar', 'في خط اللحام نبي نحلل مخاطر كل خطوة في العملية وأولوياتها', ['pfmea', 'risk-matrix']],
  ['ar', 'نبي نحسب احتمال توقف النظام بالكامل من احتمالات فشل المكونات', ['fta']],
  ['ar', 'عندنا قائمة مخاطر ونبي نصنفها حسب الاحتمال والأثر في مصفوفة', ['risk-matrix']],
  ['ar', 'إذا حصل تسرب غاز، وش احتمال كل نتيجة حسب نجاح أو فشل أنظمة الحماية؟', ['eta']],
  ['ar', 'نواجه تناقض: نبي القطعة أخف وأقوى بنفس الوقت، ونبي منهجية ابتكار تحل التناقض', ['triz']],
  ['ar', 'نبي نرسم خطوات العملية من استلام طلب العميل إلى الشحن مع نقاط القرار', ['flowchart']],
  ['ar', 'نبي نحدد الموردين والمدخلات والعملية والمخرجات والعملاء لعملية التعبئة', ['sipoc']],
  ['ar', 'نبي نحسب زمن الانتظار والمخزون بين المراحل ونعرف نسبة الوقت اللي يضيف قيمة', ['vsm']],
  ['ar', 'العامل يمشي مسافات طويلة بين المستودع والخط، ونبي نرسم مساره ونحسب المسافة', ['spaghetti-diagram']],
  ['ar', 'نبي نوثق عملية الفحص النهائي بمدخلاتها ومخرجاتها ومواردها ومقاييسها والمسؤولين عنها لتدقيق الآيزو', ['turtle']],
  ['en', 'Map the material and information flow from raw material to finished goods and find where lead time is lost.', ['vsm']],
  ['ar', 'منطقة العمل فوضوية والأدوات ضايعة، ونبي نقيّم الترتيب والنظافة ونحسنها', ['5s']],
  ['ar', 'تغيير القالب في ماكينة الحقن ياخذ ساعتين، ونبي نقلل هذا الوقت', ['smed']],
  ['ar', 'نبي نحسب الفعالية الشاملة للمعدات ومتوسط الوقت بين الأعطال لماكينات المكبس', ['tpm-metrics']],
  ['ar', 'نبي نحدد عدد بطاقات كانبان لكل قطعة حسب الطلب اليومي وزمن التوريد', ['visual-management-kanban']],
  ['ar', 'العامل أحياناً يركب القطعة بالمقلوب، ونبي طريقة تمنع الخطأ من الأساس', ['poka-yoke']],
  ['en', 'We fixed a process; now we want to standardize it and keep checking that the improvement holds.', ['sdca', 'pdca', 'control-plan']],
];

async function classify() {
  const out = [];
  for (const [lang, text, labels] of PROBLEMS) {
    const r = await call('/api/classify', { method: 'POST', body: { problem_description: text } });
    const j = r.j || {};
    const slugs = [j.top?.slug, ...(j.alternatives || []).map((a) => a.slug)].filter(Boolean);
    out.push({ lang, text: text.slice(0, 60), labels, top: slugs.slice(0, 5), matched: j.matched, category: j.category, hit1: labels.includes(slugs[0]), hit3: slugs.slice(0, 3).some((s) => labels.includes(s)), ms: r.ms, http: r.status });
    await sleep(700);
  }
  const n = out.length;
  R.classify = { n, hit1: out.filter((x) => x.hit1).length, hit3: out.filter((x) => x.hit3).length, matched: out.filter((x) => x.matched).length, ar_n: out.filter((x) => x.lang === 'ar').length, ar_hit3: out.filter((x) => x.lang === 'ar' && x.hit3).length, en_n: out.filter((x) => x.lang === 'en').length, en_hit3: out.filter((x) => x.lang === 'en' && x.hit3).length, items: out };
  save();
  log('classify', R.classify.hit1, R.classify.hit3, '/', n);
}

async function aiUnderstand() {
  const out = [];
  for (const [lang, text, labels] of PROBLEMS) {
    const c = await call('/api/cases', { method: 'POST', body: { problem_description: text, language: lang } });
    const cid = c.j?.id;
    if (!cid) { out.push({ text: text.slice(0, 60), error: c.status }); continue; }
    created.cases.push(cid);
    const u = await call('/api/ai/understand', { method: 'POST', body: { case_id: cid } });
    const und = u.j?.understanding || {};
    const rec = und.recommended?.slug;
    const alts = (und.alternatives || und.alternative_tools || []).map((a) => a.slug || a).filter(Boolean);
    const slugs = [rec, ...alts].filter(Boolean);
    out.push({ lang, text: text.slice(0, 60), labels, top: slugs.slice(0, 5), hit1: labels.includes(slugs[0]), hit3: slugs.slice(0, 3).some((s) => labels.includes(s)), ms: u.ms, http: u.status, ok: u.j?.ok, keys: Object.keys(und).slice(0, 12), err: u.j?.ok === false ? JSON.stringify(u.j).slice(0, 200) : undefined });
    log('ai', out.length, rec, u.ms);
    await sleep(2500);
  }
  const ok = out.filter((x) => x.http === 200 && x.top?.length);
  const ms = ok.map((x) => x.ms).sort((a, b) => a - b);
  R.ai_understand = { n: out.length, answered: ok.length, hit1: out.filter((x) => x.hit1).length, hit3: out.filter((x) => x.hit3).length, ms_p50: ms[Math.floor(ms.length / 2)], ms_max: ms[ms.length - 1], ms_min: ms[0], items: out };
  save();
}

// ---------------- G. AI prepare ----------------
async function aiPrepare() {
  const out = [];
  for (let k = 0; k < 3; k++) {
    const p = await call('/api/ai/prepare/pareto', { method: 'POST', body: { upload: { filename: 'defects.xlsx', content_b64: F['t14_multisheet.xlsx'] }, description: 'عيوب كثيرة في خط الإنتاج، أيها نعالج أولاً؟', note: 'خط 2 فقط' } });
    const j = p.j || {};
    const item = { http: p.status, ms: p.ms, keys: Object.keys(j).slice(0, 20), raw: JSON.stringify(j).slice(0, 1800) };
    // try to run with whatever the plan returns
    const transform = j.transform || j.plan?.transform || j.prepared?.transform;
    const mapping = j.mapping || j.plan?.mapping || j.prepared?.mapping;
    const sheet = j.sheet || j.plan?.sheet || j.prepared?.sheet;
    const rows = j.rows || j.prepared?.rows;
    let run;
    if (rows) run = await call('/api/tools/pareto/run', { method: 'POST', body: { source: { kind: 'manual', rows }, params: {} } });
    else if (transform || mapping) run = await call('/api/tools/pareto/run', { method: 'POST', body: { source: { kind: 'upload', upload: { filename: 'defects.xlsx', content_b64: F['t14_multisheet.xlsx'] }, sheet, mapping, transform }, params: {} } });
    if (run) item.run = { http: run.status, out: run.j?.output?.status, total: run.j?.output?.summary?.total, cats: (run.j?.output?.tables?.[0]?.rows || []).map((x) => `${x.category}:${x.count}`).join(' | '), errors: errs(run.j?.output) };
    out.push(item);
    log('prepare', k, p.status, p.ms, item.run?.cats);
    await sleep(4000);
  }
  R.ai_prepare = out; save();
}

// ---------------- H. AI interpret grounding ----------------
async function aiInterpret() {
  const spec = (await call('/api/tools/process-capability')).j;
  const ex = spec.inputs_schema.example;
  const r = await call('/api/tools/process-capability/run', { method: 'POST', body: { source: { kind: 'manual', rows: ex.rows }, params: ex.params } });
  const out = [];
  for (const lang of ['ar', 'en']) {
    const it = await call(`/api/results/${r.j.id}/interpret`, { method: 'POST', body: { lang } });
    out.push({ lang, http: it.status, ms: it.ms, raw: JSON.stringify(it.j).slice(0, 1500) });
    await sleep(4000);
  }
  R.ai_interpret = { result_summary: r.j?.output?.summary, items: out }; save();
}

async function cleanup() {
  let d = 0, dc = 0;
  for (const x of created.results) { const r = await call('/api/results/' + x.id, { method: 'DELETE', dev: x.dev }); if (r.status < 300) d++; await sleep(150); }
  for (const id of created.cases) { const r = await call('/api/cases/' + id, { method: 'DELETE' }); if (r.status < 300) dc++; await sleep(150); }
  R.cleanup = { results_created: created.results.length, results_deleted: d, cases_created: created.cases.length, cases_deleted: dc };
  save();
  log('cleanup', JSON.stringify(R.cleanup));
}

const steps = process.argv.slice(2);
const all = { robustness, sizes, security, exportTest, load, classify, aiUnderstand, aiPrepare, aiInterpret, cleanup };
R.started = new Date().toISOString();
for (const s of steps.length ? steps : Object.keys(all)) {
  try { await all[s](); } catch (e) { R['error_' + s] = String(e.stack || e).slice(0, 500); save(); log('ERR', s, e); }
}
R.finished = new Date().toISOString();
save();
log('DONE');
