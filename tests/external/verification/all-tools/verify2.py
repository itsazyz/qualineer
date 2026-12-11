"""Independent recomputation of 24 Qualineer tools from their built-in examples.
Input: export.json (inputs and outputs captured from the live API on 11 Dec 2026).
Each check prints site value, independent value, and MATCH/DIFF."""
import json, math, itertools, statistics as st
from collections import Counter, defaultdict
import numpy as np
from scipy import stats

D = json.load(open('export.json'))
results = []

def chk(tool, name, site, mine, tol=5e-6, note=''):
    if isinstance(site, str) or isinstance(mine, str):
        ok = str(site).lower() == str(mine).lower()
    elif site is None or mine is None:
        ok = site == mine
    else:
        ok = abs(float(site) - float(mine)) <= tol * max(1.0, abs(float(mine)))
    results.append((tool, name, site, mine, ok, note))

def R(t): return D[t]['rows']
def M(t): return D[t]['m']
def T(t, k): return D[t]['t'][k]

# 1 checksheets
r = R('checksheets'); m = M('checksheets')
chk('checksheets', 'total', m['total'], sum(x['count'] for x in r))
chk('checksheets', 'categories', m['categories'], len({x['category'] for x in r}))
chk('checksheets', 'periods', m['periods'], len({x['period'] for x in r}))
tot = Counter(); [tot.update({x['category']: x['count']}) for x in r]
chk('checksheets', 'top_category', m['top_category'], tot.most_common(1)[0][0])

# 2 scatter
r = R('scatter'); m = M('scatter'); x = np.array([a['x'] for a in r], float); y = np.array([a['y'] for a in r], float)
pr = stats.pearsonr(x, y); sr = stats.spearmanr(x, y); lr = stats.linregress(x, y)
chk('scatter', 'n', m['n'], len(x))
chk('scatter', 'pearson_r', m['pearson_r'], round(pr.statistic, 6))
chk('scatter', 'r_squared', m['r_squared'], round(pr.statistic ** 2, 6))
chk('scatter', 'spearman_rho', m['spearman_rho'], round(sr.statistic, 6))
chk('scatter', 'slope', m['slope'], round(lr.slope, 6))
chk('scatter', 'p_value', m['p_value'], round(pr.pvalue, 6), note=f'exact p = {pr.pvalue:.2e}, shown as 0 by 6-dp rounding')

# 3 box-plot (Tukey fences 1.5 IQR, numpy linear quantiles)
r = R('box-plot'); g = defaultdict(list); [g[a['group']].append(a['value']) for a in r]
out_total = 0
for row in T('box-plot', 'summary'):
    v = np.array(g[row['group']], float); q1, med, q3 = np.percentile(v, [25, 50, 75]); iqr = q3 - q1
    outs = [z for z in v if z < q1 - 1.5 * iqr or z > q3 + 1.5 * iqr]; out_total += len(outs)
    for k, val in (('q1', q1), ('median', med), ('q3', q3), ('iqr', iqr), ('min', v.min()), ('max', v.max())):
        chk('box-plot', f"{row['group']} {k}", row[k], round(val, 6))
    chk('box-plot', f"{row['group']} outliers", row['outliers'], len(outs))
chk('box-plot', 'outliers total', M('box-plot')['outliers'], out_total)

# 4 hypothesis-testing (Welch t, Hedges/Cohen d, Mann-Whitney)
r = R('hypothesis-testing'); m = M('hypothesis-testing'); g = defaultdict(list); [g[a['group']].append(a['value']) for a in r]
a, b = [np.array(v, float) for v in g.values()]
t = stats.ttest_ind(a, b, equal_var=False)
va, vb = a.var(ddof=1) / len(a), b.var(ddof=1) / len(b)
df = (va + vb) ** 2 / (va ** 2 / (len(a) - 1) + vb ** 2 / (len(b) - 1))
se = math.sqrt(va + vb); tc = stats.t.ppf(0.975, df); diff = a.mean() - b.mean()
sp = math.sqrt(((len(a) - 1) * a.var(ddof=1) + (len(b) - 1) * b.var(ddof=1)) / (len(a) + len(b) - 2))
chk('hypothesis-testing', 'mean_a', m['mean_a'], round(a.mean(), 6))
chk('hypothesis-testing', 'mean_b', m['mean_b'], round(b.mean(), 6))
chk('hypothesis-testing', 't', m['t'], round(t.statistic, 6))
chk('hypothesis-testing', 'df', m['df'], round(df, 6))
chk('hypothesis-testing', 'p_value', m['p_value'], round(t.pvalue, 6))
chk('hypothesis-testing', 'ci_low', m['ci_low'], round(diff - tc * se, 6))
chk('hypothesis-testing', 'ci_high', m['ci_high'], round(diff + tc * se, 6))
chk('hypothesis-testing', 'effect_size (Cohen d, pooled SD)', m['effect_size'], round(diff / sp, 6))
mw = stats.mannwhitneyu(a, b, alternative='two-sided')
chk('hypothesis-testing', 'mann_whitney_p', m['mann_whitney_p'], round(mw.pvalue, 6), tol=2e-3, note='tie/continuity handling may differ slightly')

# 5 run-chart (runs about the median, points on the median skipped)
r = R('run-chart'); m = M('run-chart'); v = [a['value'] for a in r]; med = float(np.median(v))
sides = [1 if z > med else -1 for z in v if z != med]
runs = 1 + sum(1 for i in range(1, len(sides)) if sides[i] != sides[i - 1])
n1 = sides.count(1); n2 = sides.count(-1)
chk('run-chart', 'median', m['median'], med)
chk('run-chart', 'runs', m['runs'], runs)
chk('run-chart', 'expected_runs (1 + n/2)', m['expected_runs'], round(1 + len(sides) / 2), note=f'Swed-Eisenhart mean = {1 + 2*n1*n2/(n1+n2):.1f}')

# 6 histogram
r = R('histogram'); m = M('histogram'); v = np.array([a['value'] for a in r], float)
chk('histogram', 'mean', m['mean'], round(v.mean(), 6)); chk('histogram', 'median', m['median'], round(float(np.median(v)), 6))
chk('histogram', 'std', m['std'], round(v.std(ddof=1), 6))
chk('histogram', 'skewness (bias-corrected)', m['skewness'], round(stats.skew(v, bias=False), 6))
chk('histogram', 'kurtosis (excess, bias-corrected)', m['kurtosis'], round(stats.kurtosis(v, bias=False), 6))
chk('histogram', 'normality_p (Shapiro-Wilk)', m['normality_p'], round(stats.shapiro(v).pvalue, 6), tol=1e-4)
chk('histogram', 'bin counts sum', sum(b['count'] for b in T('histogram', 'bins')), len(v))

# 7 interrelationship
r = R('interrelationship'); m = M('interrelationship'); out = Counter(a['cause'] for a in r); inn = Counter(a['effect'] for a in r)
chk('interrelationship', 'factors', m['factors'], len(set(out) | set(inn))); chk('interrelationship', 'links', m['links'], len(r))
chk('interrelationship', 'key_driver (max out)', m['key_driver'], out.most_common(1)[0][0])
chk('interrelationship', 'key_outcome (max in)', m['key_outcome'], inn.most_common(1)[0][0])

# 8 tree
r = R('tree'); m = M('tree'); parent = {a['node']: a['parent'] for a in r}
def depth(n): return 1 if not parent[n] else 1 + depth(parent[n])
chk('tree', 'nodes', m['nodes'], len(r)); chk('tree', 'levels', m['levels'], max(depth(n) for n in parent))
chk('tree', 'leaves', m['leaves'], len([n for n in parent if n not in set(parent.values())]))

# 9 matrix
r = R('matrix'); m = M('matrix'); rs = Counter(); cs = Counter()
for a in r: rs[a['row_item']] += a['strength']; cs[a['column_item']] += a['strength']
chk('matrix', 'links', m['links'], len([a for a in r if a['strength']]))
chk('matrix', 'strongest_row', m['strongest_row'], rs.most_common(1)[0][0]); chk('matrix', 'strongest_column', m['strongest_column'], cs.most_common(1)[0][0])

# 10 prioritization-matrix (weighted mean score)
r = R('prioritization-matrix'); m = M('prioritization-matrix'); tot = defaultdict(float); w = defaultdict(float)
for a in r: tot[a['option']] += a['weight'] * a['score']; w[a['option']] += a['weight']
sc = sorted(((tot[o] / w[o], o) for o in tot), reverse=True)
chk('prioritization-matrix', 'best_option', m['best_option'], sc[0][1]); chk('prioritization-matrix', 'best_score', m['best_score'], round(sc[0][0], 6))
chk('prioritization-matrix', 'margin', m['margin'], round(sc[0][0] - sc[1][0], 6))

# 11 benchmarking (gap % relative to benchmark, sign = better/worse)
r = R('benchmarking')
for a, row in zip(r, T('benchmarking', 'gaps')):
    g = (a['our_value'] - a['benchmark_value']) / a['benchmark_value'] * 100 * (1 if a['direction'] == 'higher' else -1)
    chk('benchmarking', f"gap {a['metric']}", row['gap'], round(g, 2), tol=6e-3)

# 12 voc-surveys (top box = 4-5, bottom box = 1-2 on a 5-point scale)
r = R('voc-surveys'); m = M('voc-surveys'); allv = [a['response'] for a in r]
chk('voc-surveys', 'overall_mean', m['overall_mean'], round(np.mean(allv), 6))
chk('voc-surveys', 'overall_top_box %', m['overall_top_box'], round(100 * sum(1 for z in allv if z >= 4) / len(allv), 6))
for row in T('voc-surveys', 'questions'):
    v = [a['response'] for a in r if a['question'] == row['question']]
    chk('voc-surveys', f"{row['question']} mean", row['mean'], round(np.mean(v), 2), tol=6e-3)

# 13 kano (standard Kano evaluation table)
ans = ['like', 'must', 'neutral', 'live', 'dislike']
TBL = ['QAAAO', 'RIIIM', 'RIIIM', 'RIIIM', 'RRRRQ']
r = R('kano'); cnt = defaultdict(Counter)
for a in r: cnt[a['requirement']][TBL[ans.index(a['functional'])][ans.index(a['dysfunctional'])]] += 1
for row in T('kano', 'kano'):
    c = cnt[row['requirement']]
    for k in 'AOMIRQ': chk('kano', f"{row['requirement'][:18]} {k}", row[k], c[k])
    better = (c['A'] + c['O']) / (c['A'] + c['O'] + c['M'] + c['I']); worse = -(c['O'] + c['M']) / (c['A'] + c['O'] + c['M'] + c['I'])
    chk('kano', f"{row['requirement'][:18]} better", row['better'], round(better, 2)); chk('kano', f"{row['requirement'][:18]} worse", row['worse'], round(worse, 2))

# 14 fta (independent events, AND = product, OR = 1 - prod(1-p))
ev = {e['id']: e for e in T('fta', 'events')}; rows = {a['id']: a for a in R('fta')}
kids = defaultdict(list); [kids[a['parent']].append(a['id']) for a in R('fta') if a['parent']]
def prob(i):
    a = rows[i]
    if not kids[i]: return float(a.get('probability') or ev[i]['probability'])
    ps = [prob(k) for k in kids[i]]
    return math.prod(ps) if a['gate'].upper() == 'AND' else 1 - math.prod(1 - p for p in ps)
chk('fta', 'top_probability', M('fta')['top_probability'], round(prob('TOP'), 6))
def cuts(i):
    a = rows[i]
    if not kids[i]: return [frozenset([i])]
    sets = [cuts(k) for k in kids[i]]
    if a['gate'].upper() == 'OR': return [c for s in sets for c in s]
    return [frozenset().union(*combo) for combo in itertools.product(*sets)]
cs = set(cuts('TOP')); mcs = [c for c in cs if not any(o < c for o in cs)]
chk('fta', 'minimal cut sets', M('fta')['cut_sets'], len(mcs)); chk('fta', 'single points', M('fta')['single_points'], sum(1 for c in mcs if len(c) == 1))

# 15 eta
r = R('eta'); f0 = D['eta']['p']['initiating_frequency']; ps = [a['success_probability'] for a in r]
chk('eta', 'paths', M('eta')['paths'], 2 ** len(ps)); chk('eta', 'all_fail_frequency', M('eta')['all_fail_frequency'], round(f0 * math.prod(1 - p for p in ps), 6))
chk('eta', 'safe_share %', M('eta')['safe_share'], round(100 * math.prod(ps), 2))

# 16 risk-matrix (score = L x S)
for row in T('risk-matrix', 'risks'): chk('risk-matrix', f"score {row['risk'][:20]}", row['score'], row['likelihood'] * row['severity'])
chk('risk-matrix', 'max_score', M('risk-matrix')['max_score'], max(a['likelihood'] * a['severity'] for a in R('risk-matrix')))

# 17 dfmea (RPN = S x O x D, threshold 100, high severity >= 9)
r = R('dfmea'); m = M('dfmea'); rp = [a['severity'] * a['occurrence'] * a['detection'] for a in r]
chk('dfmea', 'max_rpn', m['max_rpn'], max(rp)); chk('dfmea', 'mean_rpn', m['mean_rpn'], round(np.mean(rp), 6))
chk('dfmea', 'above_threshold (>100)', m['above_threshold'], sum(1 for z in rp if z > 100), note='threshold 100 is the tool default')
chk('dfmea', 'high_severity (>=9)', m['high_severity'], sum(1 for a in r if a['severity'] >= 9))

# 18 qfd (score = sum importance x relationship)
r = R('qfd'); sc = Counter()
for a in r:
    if str(a['relationship']).strip(): sc[a['characteristic']] += a['importance'] * float(a['relationship'])
for row in T('qfd', 'priorities'): chk('qfd', f"score {row['characteristic'][:20]}", row['score'], sc[row['characteristic']])
chk('qfd', 'top_share_pct', M('qfd')['top_share_pct'], round(100 * max(sc.values()) / sum(sc.values()), 6))

# 19 5s (score 1-5 -> % of 5)
r = R('5s'); m = M('5s')
chk('5s', 'overall_pct', m['overall_pct'], round(100 * sum(a['score'] for a in r) / (5 * len(r)), 6))
for k, name in (('sort_pct', 'Sort'), ('sustain_pct', 'Sustain')):
    v = [a['score'] for a in r if a['s'] == name]; chk('5s', k, m[k], round(100 * sum(v) / (5 * len(v)), 6))

# 20 kanban (cards = ceil(D x L x (1+s) / C))
for a, row in zip(R('visual-management-kanban'), T('visual-management-kanban', 'kanban')):
    raw = a['daily_demand'] * a['lead_time_days'] * (1 + a['safety_pct'] / 100) / a['container_qty']
    chk('kanban', f"cards {a['part']}", row['cards'], math.ceil(round(raw, 9))); chk('kanban', f"max_wip {a['part']}", row['max_wip'], math.ceil(round(raw, 9)) * a['container_qty'])
chk('kanban', 'total_cards', M('visual-management-kanban')['total_cards'], sum(r['cards'] for r in T('visual-management-kanban', 'kanban')))

# 21 smed
r = R('smed'); m = M('smed')
cur = sum(a['duration_min'] for a in r if a['type'] == 'internal')
prop = sum(a['duration_min'] * (1 - a['reduction_pct'] / 100) for a in r if a['type'] == 'internal' and a['convert'] != 'yes')
chk('smed', 'current_changeover_min (internal)', m['current_changeover_min'], cur); chk('smed', 'proposed_changeover_min', m['proposed_changeover_min'], round(prop, 6))
chk('smed', 'reduction_pct', m['reduction_pct'], round(100 * (cur - prop) / cur, 6))

# 22 kaizen-gemba
r = R('kaizen-gemba'); m = M('kaizen-gemba'); imp = [(a['before'] - a['after']) / a['before'] * 100 for a in r if a.get('before')]
chk('kaizen-gemba', 'avg_improvement_pct', m['avg_improvement_pct'], round(np.mean(imp), 6))
chk('kaizen-gemba', 'improved_items', m['improved_items'], sum(1 for a in r if a.get('before') is not None and a['after'] < a['before']))

# 23 spaghetti
r = sorted(R('spaghetti-diagram'), key=lambda a: a['seq']); legs = [math.dist((r[i]['x'], r[i]['y']), (r[i + 1]['x'], r[i + 1]['y'])) for i in range(len(r) - 1)]
chk('spaghetti', 'distance_per_cycle_m', M('spaghetti-diagram')['distance_per_cycle_m'], round(sum(legs), 6))
chk('spaghetti', 'longest_leg_m', M('spaghetti-diagram')['longest_leg_m'], round(max(legs), 6))

# 24 vsm (takt = available s/day / demand; wait = WIP / demand; lead = waits + all CTs in production days)
r = R('vsm'); m = M('vsm'); p = D['vsm']['p']; avail = p['available_minutes'] * p.get('shifts_per_day', 1) * 60; dem = p['daily_demand']
waits = sum(a['wip_units'] / dem for a in r); ct = sum(a['cycle_time_s'] for a in r); va = sum(a['cycle_time_s'] for a in r if a['value_added'] == 'yes')
lead = waits + ct / avail
chk('vsm', 'takt_time_s', m['takt_time_s'], round(avail / dem, 6)); chk('vsm', 'lead_time_days', m['lead_time_days'], round(lead, 6))
chk('vsm', 'value_added_s', m['value_added_s'], va); chk('vsm', 'pce_pct', m['pce_pct'], round(100 * va / (lead * avail), 6))
chk('vsm', 'bottleneck_ct_s', m['bottleneck_ct_s'], max(a['cycle_time_s'] / (a.get('uptime_pct', 100) / 100) for a in r))
chk('vsm', 'total_wip', m['total_wip'], sum(a['wip_units'] for a in r))

ok = sum(1 for x in results if x[4]); tools = sorted({x[0] for x in results})
bad = [x for x in results if not x[4]]
print(f"checks {len(results)}  match {ok}  diff {len(bad)}  tools {len(tools)}")
for x in bad: print('DIFF', x)
json.dump([dict(tool=a, check=b, site=c, independent=d, match=e, note=f) for a, b, c, d, e, f in results], open('verify2_results.json', 'w'), ensure_ascii=False, indent=1, default=str)
for t in tools:
    xs = [x for x in results if x[0] == t]; print(f"{t:22s} {sum(1 for x in xs if x[4])}/{len(xs)}")
