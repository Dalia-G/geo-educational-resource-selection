"""Revision round 2: agreement of (a) the LLM evaluator and (b) the second blinded rater with the first reviewer (D.G.).
Statistics per dimension: percent agreement, Cohen's kappa and Gwet's AC1 on the three categories (pass/fail/uncertain),
and, for the binary fail-vs-pass comparison (items rated uncertain by either side excluded), sensitivity and specificity for 'fail'.
Usage: python3 scripts/agreement_r2.py   (second-rater part runs only if the returned sheet contains ratings)."""
import csv, json, os, glob, collections
import numpy as np
R = '/home/user/workspace/repo'; B = '/home/user/workspace/revision_r1'
DIMS = ['claim_support', 'no_contradiction', 'evidence_support', 'query_responsiveness']; CATS = ['pass', 'fail', 'uncertain']
look = {r['audit_id']: r['request_id'] for r in csv.DictReader(open(f'{R}/audit_lookup.csv', encoding='utf-8-sig'))}
human = {look[r['audit_id']]: r for r in csv.DictReader(open(f'{R}/human_audit_joined.csv', encoding='utf-8-sig'))}
key = list(csv.DictReader(open(f'{B}/second_rater/key_do_not_open/second_rater_key.csv', encoding='utf-8-sig')))
sr_ids = {r['request_id'] for r in key}

def stats(a, b):
    n = len(a); po = sum(x == y for x, y in zip(a, b)) / n
    pa = collections.Counter(a); pb = collections.Counter(b)
    pe = sum(pa[c] * pb[c] for c in CATS) / n ** 2
    kappa = (po - pe) / (1 - pe) if pe < 1 else float('nan')
    pi = {c: (pa[c] + pb[c]) / (2 * n) for c in CATS}; Q = sum(1 for c in CATS if pi[c] > 0) or 1
    pe_g = sum(p * (1 - p) for p in pi.values()) / (len(CATS) - 1)
    ac1 = (po - pe_g) / (1 - pe_g)
    bin_ = [(x, y) for x, y in zip(a, b) if x != 'uncertain' and y != 'uncertain']
    tp = sum(x == 'fail' and y == 'fail' for x, y in bin_); fn = sum(x == 'fail' and y == 'pass' for x, y in bin_)
    tn = sum(x == 'pass' and y == 'pass' for x, y in bin_); fp = sum(x == 'pass' and y == 'fail' for x, y in bin_)
    return {'n': n, 'percent_agreement': po, 'cohen_kappa': kappa, 'gwet_ac1': ac1,
            'reference_fail': sum(x == 'fail' for x in a), 'other_fail': sum(y == 'fail' for y in b),
            'binary_n': len(bin_), 'tp': tp, 'fn': fn, 'tn': tn, 'fp': fp,
            'sensitivity_fail': tp / (tp + fn) if tp + fn else None, 'specificity_fail': tn / (tn + fp) if tn + fp else None}

def block(ref, other, ids):
    ids = [i for i in ids if i in ref and i in other]
    return {d: stats([ref[i][d] for i in ids], [other[i][d] for i in ids]) for d in DIMS}

out = {}
# (a) LLM evaluator
judge = {}
for f in glob.glob(f'{B}/llm_judge/runs/*.json'):
    j = json.load(open(f)); judge[j['request_id']] = j['rating']
out['llm_judge_n'] = len(judge)
out['llm_vs_first_all'] = block(human, judge, sorted(judge))
out['llm_vs_first_sr_subset'] = block(human, judge, sorted(sr_ids))
scope = collections.Counter(judge[i]['claim_support_scope'] for i in judge if judge[i]['claim_support'] == 'fail')
both_fail = collections.Counter(judge[i]['claim_support_scope'] for i in judge if judge[i]['claim_support'] == 'fail' and human[i]['claim_support'] == 'fail')
out['llm_scope_all_llm_fails'] = dict(scope); out['llm_scope_where_both_fail'] = dict(both_fail)
out['llm_scope_sr_subset'] = dict(collections.Counter(judge[i]['claim_support_scope'] for i in judge if i in sr_ids and judge[i]['claim_support'] == 'fail' and human[i]['claim_support'] == 'fail'))
out['llm_sr_subset_complete'] = sum(i in judge for i in sr_ids)
cond = collections.defaultdict(collections.Counter)
for i, r in judge.items(): cond[i.split('__')[-1]][r['claim_support']] += 1
out['llm_claim_support_by_condition'] = {c: dict(v) for c, v in cond.items()}
# (b) second rater
sheet = f'{B}/second_rater/returned/second_rater_rating_sheet_completed.xlsx'
if os.path.exists(sheet):
    import openpyxl
    ws = openpyxl.load_workbook(sheet, data_only=True)['Ratings']; hdr = [c.value for c in ws[1]]
    k2r = {r['second_rater_id']: r['request_id'] for r in key}; sr = {}
    for row in ws.iter_rows(min_row=2, values_only=True):
        d = dict(zip(hdr, row))
        if d.get('claim_support'): sr[k2r[d['item_id']]] = {x: str(d[x]).strip().lower() for x in DIMS + ['claim_support_scope']}
    out['second_rater_n'] = len(sr)
    out['second_vs_first'] = block(human, sr, sorted(sr))
    out['second_vs_llm'] = block(sr, judge, sorted(sr))
    norm = {'other resources only': 'other_only', 'other_only': 'other_only', 'target only': 'target_only', 'target_only': 'target_only', 'both': 'both'}
    out['second_rater_scope_all_fails'] = dict(collections.Counter(norm.get(sr[i]['claim_support_scope'], sr[i]['claim_support_scope']) for i in sr if sr[i]['claim_support'] == 'fail'))
    out['second_rater_scope_where_both_fail'] = dict(collections.Counter(norm.get(sr[i]['claim_support_scope'], sr[i]['claim_support_scope']) for i in sr if sr[i]['claim_support'] == 'fail' and human[i]['claim_support'] == 'fail'))
    out['second_rater_cs_counts'] = dict(collections.Counter(sr[i]['claim_support'] for i in sr))
else:
    out['second_rater'] = 'pending: completed sheet not yet returned'
json.dump(out, open(f'{B}/analysis_r2/agreement_r2.json', 'w'), indent=1)
for k in ('llm_vs_first_all', 'llm_vs_first_sr_subset'):
    print(k, {d: (v['n'], round(v['percent_agreement'], 3), round(v['cohen_kappa'], 3), round(v['gwet_ac1'], 3), v['sensitivity_fail'] and round(v['sensitivity_fail'], 3), v['specificity_fail'] and round(v['specificity_fail'], 3)) for d, v in out[k].items()})
print(out['llm_scope_all_llm_fails'], out['llm_scope_where_both_fail'], out['llm_claim_support_by_condition'])
