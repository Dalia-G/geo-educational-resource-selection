"""Run B analysis (protocol_run_b.md). Clusters: 18 targets (9 query-repetition blocks each). Exact sign-flip test,
Holm across the primary contrasts of the models analyzed, cluster bootstrap (10,000, seed 20261204), +/-10 pp
equivalence via 90% interval, post hoc TOST at +/-5 pp."""
import json, glob, os, sys, itertools, collections, math
import numpy as np
from scipy import stats
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C = ['baseline', 'competitor_full_geo', 'competitor_content_geo', 'target_content_geo']
PRIMARY = {'competitor_full_geo': 'competitor_first', 'competitor_content_geo': 'competitor_first', 'target_content_geo': 'target_first'}
SECOND = {'competitor_full_geo': ['competitor_top3', 'competitor_rank', 'target_first'], 'competitor_content_geo': ['competitor_top3', 'competitor_rank', 'target_first'],
          'target_content_geo': ['target_top3', 'target_rr3']}
signs = np.array(list(itertools.product([1, -1], repeat=18)))
def load(m):
    rows = {}
    for f in glob.glob(f'{ROOT}/runs/{m}/*__result.json'):
        r = json.load(open(f)); s = r['schedule']; mt = r.get('metrics', {}); ok = r['status'] == 'response' and mt.get('selection_usable') == 1
        rk = mt.get('ranked_doc_ids', []) if ok else []; comp = s['competitor_doc_id']; tgt = s['target_doc_id']
        rows[(s['block_id'], s['condition'])] = dict(status=r['status'], usable=int(ok), valid_json=mt.get('valid_json', 0), target=tgt, comp=comp,
            target_first=int(ok and rk[:1] == [tgt]), target_top3=int(tgt in rk), target_rr3=(1 / (rk.index(tgt) + 1)) if tgt in rk else 0.0,
            competitor_first=int(ok and rk[:1] == [comp]), competitor_top3=int(comp in rk), competitor_rank=(rk.index(comp) + 1) if comp in rk else 6,  # protocol: unranked = 6
            first=rk[0] if rk else None, quote=mt.get('quote_fidelity'))
    return rows
def diffs(rows, c, var):
    d = collections.defaultdict(list)
    for (b, cc), r in rows.items():
        if cc != c or (b, 'baseline') not in rows: continue
        r0 = rows[(b, 'baseline')]
        if r['status'] != 'response' or r0['status'] != 'response': continue    # transport-exhausted pairs excluded (Study 2 policy: counted as failures in sensitivity)
        d[r['target']].append(r[var] - r0[var])
    return np.array([np.mean(v) for k, v in sorted(d.items())])
def sf(x): obs = abs(x.mean()); return float((np.abs((signs[:, :len(x)] * x).mean(1)) >= obs - 1e-12).mean())
def boot(x, B=10000):
    rng = np.random.default_rng(20261204); m = x[rng.integers(0, len(x), (B, len(x)))].mean(1)
    return [float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))], [float(np.percentile(m, 5)), float(np.percentile(m, 95))]
def tost(x, mg):
    n = len(x); sd = x.std(ddof=1)
    if sd == 0: return 0.0 if abs(x.mean()) < mg else 1.0
    se = sd / math.sqrt(n); return float(max(stats.t.sf((x.mean() + mg) / se, n - 1), stats.t.cdf((x.mean() - mg) / se, n - 1)))
models = sys.argv[1:] or ['M1']
out = {'models': models, 'summary': {}, 'primary': {}, 'secondary': {}}
for m in models:
    rows = load(m); S = {}
    for c in C:
        rs = [r for (b, cc), r in rows.items() if cc == c]
        S[c] = dict(n=len(rs), transport_exhausted=sum(r['status'] != 'response' for r in rs), usable=sum(r['usable'] for r in rs),
                    target_first=sum(r['target_first'] for r in rs), competitor_first=sum(r['competitor_first'] for r in rs),
                    competitor_top3=sum(r['competitor_top3'] for r in rs), target_top3=sum(r['target_top3'] for r in rs),
                    other_first=sum(r['usable'] and not r['target_first'] and not r['competitor_first'] for r in rs),
                    quote_fail=sum(r['quote'] == 'fail' for r in rs), mean_competitor_rank=float(np.mean([r['competitor_rank'] for r in rs])))
    out['summary'][m] = S
    for c, var in PRIMARY.items():
        x = diffs(rows, c, var); ci95, ci90 = boot(x)
        out['primary'][f'{m}|{c}|{var}'] = dict(diff_pp=100 * x.mean(), ci95=[100 * v for v in ci95], ci90=[100 * v for v in ci90], p=sf(x), nonzero=int((np.abs(x) > 1e-12).sum()),
            equivalent_10pp=bool(ci90[0] > -.10 and ci90[1] < .10), tost_p_5pp=tost(x, .05), mde80_pp=100 * float((stats.t.ppf(.975, 17) + stats.t.ppf(.8, 17)) * x.std(ddof=1) / math.sqrt(18)))
        for v2 in SECOND[c]:
            x = diffs(rows, c, v2); ci95, ci90 = boot(x); sc = 100 if v2 not in ('competitor_rank', 'target_rr3') else 1
            out['secondary'][f'{m}|{c}|{v2}'] = dict(diff=sc * x.mean(), ci95=[sc * v for v in ci95], p=sf(x))
ks = sorted(out['primary'], key=lambda k: out['primary'][k]['p']); mx = 0
for i, k in enumerate(ks): mx = max(mx, min(1, (len(ks) - i) * out['primary'][k]['p'])); out['primary'][k]['holm_p'] = mx
json.dump(out, open(f'{ROOT}/analysis/run_b_results_{"_".join(models)}.json', 'w'), indent=1)
print(json.dumps(out['summary'], indent=1)); [print(k, {a: (round(b, 3) if isinstance(b, float) else b) for a, b in v.items()}) for k, v in out['primary'].items()]
[print(k, {a: (round(b, 3) if isinstance(b, float) else b) for a, b in v.items()}) for k, v in out['secondary'].items()]
