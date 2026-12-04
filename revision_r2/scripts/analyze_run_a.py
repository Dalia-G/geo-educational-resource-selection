"""Run A (revision round 2): schema-enforced replication of Study 1 on Nemotron 3 Ultra. Same analysis as Study 1."""
import json, sys, os, collections, statistics
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyze_revision import *
rows = load_new('M1_schema'); oct_ = load_oct()
res = {'summary': summary(rows), 'n_results': len(rows)}
cA = cells(rows); con = {g: contrast(cA, 'baseline', cA, g) for g in GEO}; holm(con); res['geo_vs_baseline'] = con
cO = cells(oct_); res['schema_vs_prompt_only_same_blocks'] = {c: contrast(cO, c, cA, c) for c in ['baseline'] + GEO}
import glob
fr = collections.Counter(); usage = []; trunc = 0; ids = set()
for f in glob.glob('runs/M1_schema/*__result.json'):
    r = json.load(open(f)); m = r.get('metrics', {}); fr[m.get('finish_reason')] += 1; ids.add(r.get('returned_model'))
    if r.get('usage'): usage.append(r['usage']['completion_tokens'])
st = [json.load(open(f))['started_utc'] for f in glob.glob('runs/M1_schema/*__attempt_1.json')]
res['finish_reasons'] = dict(fr); res['returned_models'] = sorted(ids); res['completion_tokens_median'] = statistics.median(usage)
res['window_utc'] = [min(st), max(st)]
res['attempts'] = dict(collections.Counter(f.split('__')[-1] for f in glob.glob('runs/M1_schema/*__attempt_*.json')))
json.dump(res, open('analysis_r2/run_a_schema_results.json', 'w'), indent=1); print(json.dumps(res, indent=1))
