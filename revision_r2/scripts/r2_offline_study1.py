"""Revision round 2: offline analyses of the archived Study 1 responses (648 requests, prompt-only JSON).
No new model calls. Outputs go to analysis_r2/."""
import csv, json, re, math, itertools, collections, random
import numpy as np
from scipy import stats
from rank_bm25 import BM25Okapi
R = '/home/user/workspace/repo'; P = 'plan'; OUT = 'analysis_r2'
COND = ['baseline', 'entity_structure_geo', 'faq_geo', 'full_geo']
met = list(csv.DictReader(open(f'{R}/per_response_metrics.csv', encoding='utf-8-sig')))
raw = {r['request_id']: r for r in csv.DictReader(open(f'{R}/refusal_review_all_648_reviewed_utf8.csv', encoding='utf-8-sig'))}
maps = json.load(open(f'{P}/api_label_mappings.json'))
qs = {r['query_id']: r for r in csv.DictReader(open(f'{P}/main_study_query_set.csv', encoding='utf-8-sig'))}
grades = collections.defaultdict(dict)
for r in csv.DictReader(open(f'{P}/evaluation_labels.csv', encoding='utf-8-sig')): grades[r['query_id']][r['doc_id']] = int(r['relevance_0_to_3'])
docs = {c: {f'DOC_{i:03d}': open(f'corpus/{c}/DOC_{i:03d}_{c}.md', encoding='utf-8-sig').read() for i in range(1, 19)} for c in COND + ['padded_baseline']}
target = {q: v['primary_doc_id'] for q, v in qs.items()}
cluster = lambda qid: target[qid]          # 18 target clusters (3 query types x 3 repetitions each)
res = {}
STOP = set('a an the of to in for and or on with about which what course courses i want learn should use is are that how do does from by as my me can be it this there into their its at'.split())
tok = lambda s: [w for w in re.findall(r'[a-z0-9]+', s.lower())]
ctok = lambda s: [w for w in tok(s) if w not in STOP]

# ---------- 1. Lexical baselines and query-target overlap ----------
lex = {}
for c in COND + ['padded_baseline']:
    ids = sorted(docs[c]); bm = BM25Okapi([tok(docs[c][d]) for d in ids])
    from sklearn.feature_extraction.text import TfidfVectorizer
    tv = TfidfVectorizer(stop_words='english'); X = tv.fit_transform([docs[c][d] for d in ids])
    h_bm = h_tf = 0; rr = 0; per = {}
    for q, v in qs.items():
        s = bm.get_scores(tok(v['query_text'])); order = [ids[i] for i in np.argsort(-s, kind='stable')]
        t = (X @ tv.transform([v['query_text']]).T).toarray().ravel(); top_tf = ids[int(np.argmax(t))]
        h_bm += order[0] == target[q]; h_tf += top_tf == target[q]; rr += 1 / (order.index(target[q]) + 1)
        per[q] = dict(bm25_top1=order[0], bm25_target_rank=order.index(target[q]) + 1, tfidf_top1=top_tf)
    lex[c] = dict(n_queries=54, bm25_top1_target=h_bm, tfidf_top1_target=h_tf, bm25_mrr=rr / 54, per_query=per)
ov = []
for q, v in qs.items():
    qt = set(ctok(v['query_text'])); dt = set(ctok(docs['baseline'][target[q]]))
    others = [len(qt & set(ctok(docs['baseline'][d]))) / max(1, len(qt)) for d in docs['baseline'] if d != target[q]]
    ov.append(dict(query_id=q, type=v['query_type'], n_content_terms=len(qt), target_coverage=len(qt & dt) / max(1, len(qt)),
                   target_jaccard=len(qt & dt) / max(1, len(qt | dt)), max_nontarget_coverage=max(others),
                   bm25_target_rank=lex['baseline']['per_query'][q]['bm25_target_rank']))
csv_w = lambda name, rows: (lambda w: (w.writeheader(), w.writerows(rows)))(csv.DictWriter(open(f'{OUT}/{name}', 'w', newline=''), fieldnames=list(rows[0])))
csv_w('query_target_overlap.csv', ov)
bytype = {t: {k: float(np.mean([o[k] for o in ov if o['type'] == t])) for k in ('target_coverage', 'target_jaccard', 'max_nontarget_coverage')} | {'bm25_top1': sum(o['bm25_target_rank'] == 1 for o in ov if o['type'] == t), 'n': sum(o['type'] == t for o in ov)} for t in ('topic', 'learner_intent', 'task_oriented')}
res['lexical'] = {c: {k: v for k, v in lex[c].items() if k != 'per_query'} for c in lex}
res['overlap'] = dict(all={k: float(np.mean([o[k] for o in ov])) for k in ('target_coverage', 'target_jaccard', 'max_nontarget_coverage')},
                      share_target_coverage_gt_nontarget=sum(o['target_coverage'] > o['max_nontarget_coverage'] for o in ov) / 54, by_type=bytype)

# ---------- 2. Liberal repair of malformed outputs ----------
def strict(s):
    try: return json.loads(s)
    except Exception: return None
def liberal(s):
    s2 = re.sub(r'^```(?:json)?|```$', '', s.strip()).strip()
    fixed = re.sub(r'\\"(\s*[}\]\n,])', r'"\1', re.sub(r'(:\s*)\\"', r'\1"', s2))   # stray backslash before value delimiters
    o = strict(fixed)
    if isinstance(o, dict): return o, 'delimiter_repair'
    m = re.search(r'"ranked_resource_ids"\s*:\s*\[([^\]]*)\]', s2)
    if m:
        ids = re.findall(r'R\d{2}', m.group(1)); a = re.search(r'"answer"\s*:\s*"(.*?)"\s*,\s*"cited_resource_ids"', s2, re.S)
        return {'ranked_resource_ids': ids, 'answer': a.group(1) if a else '', 'abstain': False}, 'field_extraction'
    return None, 'unrecoverable'
rows = []
for m in met:
    rid = m['request_id']; txt = raw[rid]['exact_original_content']; o = strict(txt); how = 'strict'
    if not isinstance(o, dict): o, how = liberal(txt)
    mp = maps[m['block_id']]; ranked = [mp.get(x) for x in (o or {}).get('ranked_resource_ids', [])] if o else []
    ans = (o or {}).get('answer', '') or ''
    g = [grades[m['query_id']].get(d, 0) if d else 0 for d in ranked]
    # position-adjusted word share (Aggarwal et al.): sentence words weighted by exp(-position/N), split across resources cited in the sentence
    sents = [s for s in re.split(r'(?<=[.!?])\s+', ans) if s.strip()]; N = max(1, len(sents)); share = collections.Counter(); tot = 0
    for i, s in enumerate(sents):
        cited = set(mp.get(x) for x in re.findall(r'R\d{2}', s) if x in mp)
        if not cited: continue
        w = len(s.split()) * math.exp(-i / N); tot += w
        for d in cited: share[d] += w / len(cited)
    rows.append(dict(request_id=rid, block_id=m['block_id'], query_id=m['query_id'], query_type=qs[m['query_id']]['query_type'], cluster=cluster(m['query_id']),
        condition=m['condition'], strict_valid=int(m['selection_usable'] == 'True'), parse_route=how, recovered=int(o is not None),
        target_first_strict=int(m['target_hit_at_1'] == '1' and m['selection_usable'] == 'True'),
        target_first_liberal=int(bool(ranked) and ranked[0] == target[m['query_id']]),
        rank2_grade=g[1] if len(g) > 1 else '', rank3_grade=g[2] if len(g) > 2 else '', n_ranked=len(ranked),
        n_resources_mentioned=len(set(re.findall(r'R\d{2}', ans))), answer_words=len(ans.split()),
        target_word_share=(share[target[m['query_id']]] / tot) if tot else '', finish_reason=m['finish_reason'], raw_chars=len(txt)))
csv_w('study1_request_level_r2.csv', rows)
mal = [r for r in rows if not r['strict_valid']]
res['malformed'] = dict(n=len(mal), by_condition=dict(collections.Counter(r['condition'] for r in mal)),
    repair_routes=dict(collections.Counter(r['parse_route'] for r in mal)),
    repaired_target_first={c: [sum(r['target_first_liberal'] for r in mal if r['condition'] == c), sum(r['condition'] == c for r in mal)] for c in COND},
    by_query=dict(collections.Counter(r['query_id'] for r in mal).most_common()), by_query_type=dict(collections.Counter(r['query_type'] for r in mal)),
    by_cluster=dict(collections.Counter(r['cluster'] for r in mal).most_common()), blocks_with_any=len({r['block_id'] for r in mal}),
    finish_reasons=dict(collections.Counter(r['finish_reason'] for r in mal)),
    raw_chars_mean_malformed=float(np.mean([r['raw_chars'] for r in mal])), raw_chars_mean_valid=float(np.mean([r['raw_chars'] for r in rows if r['strict_valid']])))
# Cochran's Q on malformed indicator across the four conditions within blocks
blocks = sorted({r['block_id'] for r in rows}); B = {(r['block_id'], r['condition']): r for r in rows}
Y = np.array([[1 - B[(b, c)]['strict_valid'] for c in COND] for b in blocks]); k = 4
Tj = Y.sum(0); Ti = Y.sum(1); Qc = (k - 1) * (k * (Tj ** 2).sum() - Tj.sum() ** 2) / (k * Ti.sum() - (Ti ** 2).sum())
res['malformed']['cochran_q'] = dict(Q=float(Qc), df=3, p=float(stats.chi2.sf(Qc, 3)))

# mechanism: the character at which strict parsing fails and what the quoted resource text looks like at that point
jf = list(csv.DictReader(open(f'{R}/json_failure_details.csv', encoding='utf-8-sig'))); mech = []
for j in jf:
    rid = j['request_id']; txt = raw[rid]['exact_original_content']; m = next(x for x in met if x['request_id'] == rid)
    col = int(j['column'] or 0); ln = int(j['line'] or 1); pos = sum(len(l) + 1 for l in txt.split('\n')[:ln - 1]) + col - 1
    seg = txt[max(0, pos - 200):pos]; q = seg.rsplit('"quote"', 1)[-1]
    inq = '"quote"' in seg; start = re.sub(r'^\s*:\s*"', '', q)[:60]
    mech.append(dict(request_id=rid, condition=m['condition'], query_id=m['query_id'], error=j['parser_error'], error_in_evidence_quote=int(inq or '"evidence_quotes"' in txt[:pos][-400:]),
        rel_position=round(pos / max(1, len(txt)), 3), quote_start=start.replace('\n', ' '),
        starts_heading=int(bool(re.match(r'\s*#', start))), starts_bullet=int(bool(re.match(r'\s*[-*\u2022]', start))),
        faq_text=int(bool(re.search(r'\bQ:|\?\s|Frequently|FAQ', q))), backslash_quote=int(j['contains_backslash_quote'] == 'True')))
csv_w('malformed_mechanism.csv', mech)
pat = re.compile(r'"quote"\s*:\s*\\"')
res['malformed']['escaped_quote_delimiter_pattern'] = dict(in_malformed=sum(bool(pat.search(raw[r['request_id']]['exact_original_content'])) for r in mal), n_malformed=len(mal),
    in_valid=sum(bool(pat.search(raw[r['request_id']]['exact_original_content'])) for r in rows if r['strict_valid']))
res['malformed']['mechanism'] = dict(n_with_parser_detail=len(mech), **{k: sum(x[k] for x in mech) for k in ('error_in_evidence_quote', 'starts_heading', 'starts_bullet', 'faq_text', 'backslash_quote')},
    errors=dict(collections.Counter(x['error'] for x in mech)), rel_position_median=float(np.median([x['rel_position'] for x in mech])),
    by_condition={c: {k: sum(x[k] for x in mech if x['condition'] == c) for k in ('starts_heading', 'starts_bullet', 'faq_text')} | {'n': sum(x['condition'] == c for x in mech)} for c in COND})

# ---------- 3. Paired contrasts with cluster inference ----------
signs = np.array(list(itertools.product([1, -1], repeat=18)))
def cluster_diffs(var, c, ref='baseline', keep=lambda r: True):
    d = collections.defaultdict(list)
    for b in blocks:
        a, r0 = B[(b, c)], B[(b, ref)]
        if a[var] == '' or r0[var] == '' or not (keep(a) and keep(r0)): continue
        d[a['cluster']].append(float(a[var]) - float(r0[var]))
    return np.array([np.mean(v) for v in d.values()])
def signflip_p(x, delta=0.0):
    y = x - delta; obs = abs(y.mean()); return float((np.abs((signs[:, :len(y)] * y).mean(1)) >= obs - 1e-12).mean())
def test_inversion_ci(x, alpha=0.05):
    """Hodges-Lehmann-type inversion of the exact sign-flip test: bisection for the shift at which p crosses alpha."""
    m = float(x.mean())
    def edge(direction):
        lo, hi = 0.0, float(np.ptp(x)) + 1.0   # bracket: p(m) = 1 > alpha; p at the far end ~ 0
        for _ in range(30):
            mid = (lo + hi) / 2
            if signflip_p(x, m + direction * mid) > alpha: lo = mid
            else: hi = mid
        return m + direction * lo
    return [edge(-1), edge(1)]
def bca(x):
    if np.allclose(x, x[0]): return [float(x[0]), float(x[0])]
    r = stats.bootstrap((x,), np.mean, method='BCa', n_resamples=20000, random_state=np.random.default_rng(20261204), confidence_level=0.95)
    return [float(r.confidence_interval.low), float(r.confidence_interval.high)]
def tost(x, m):
    n = len(x); se = x.std(ddof=1) / math.sqrt(n) if x.std() > 0 else 1e-12; t1 = (x.mean() + m) / se; t2 = (x.mean() - m) / se
    return float(max(stats.t.sf(t1, n - 1), stats.t.cdf(t2, n - 1)))
def mde(x):
    n = len(x); sd = x.std(ddof=1); return float((stats.t.ppf(.975, n - 1) + stats.t.ppf(.8, n - 1)) * sd / math.sqrt(n))
con = {}
for var, keep in (('target_first_strict', lambda r: True), ('target_first_liberal', lambda r: True), ('target_first_strict_complete', lambda r: r['strict_valid'] == 1),
                  ('answer_words', lambda r: r['recovered'] == 1), ('n_resources_mentioned', lambda r: r['recovered'] == 1), ('target_word_share', lambda r: r['recovered'] == 1),
                  ('rank2_grade', lambda r: True), ('rank3_grade', lambda r: True), ('strict_valid', lambda r: True)):
    v = 'target_first_strict' if var == 'target_first_strict_complete' else var
    for c in COND[1:]:
        x = cluster_diffs(v, c, keep=keep); key = f'{var}|{c}'
        con[key] = dict(n_clusters=len(x), diff=float(x.mean()), p_signflip=signflip_p(x), ci95_bca=bca(x), ci95_test_inversion=test_inversion_ci(x),
                        tost_p_5pp=tost(x, .05) if 'first' in var or var == 'strict_valid' else None, mde_80=mde(x))
res['contrasts'] = con
res['levels'] = {var: {c: float(np.mean([float(r[var]) for r in rows if r['condition'] == c and r[var] != '' and (r['recovered'] or 'first' in var)])) for c in COND}
                 for var in ('target_first_strict', 'target_first_liberal', 'answer_words', 'n_resources_mentioned', 'target_word_share', 'rank2_grade', 'rank3_grade')}
res['rank23_relevant_share'] = {c: float(np.mean([int(r[k]) > 0 for r in rows if r['condition'] == c for k in ('rank2_grade', 'rank3_grade') if r[k] != ''])) for c in COND}
# Table 3 block counts (strict scoring; malformed = not first)
res['block_counts'] = {c: dict(collections.Counter('improved' if B[(b, c)]['target_first_strict'] > B[(b, 'baseline')]['target_first_strict'] else 'worsened'
                       if B[(b, c)]['target_first_strict'] < B[(b, 'baseline')]['target_first_strict'] else 'unchanged' for b in blocks)) for c in COND[1:]}
# ---------- 4. Mixed-effects logistic regression ----------
import pandas as pd
from statsmodels.genmod.bayes_mixed_glm import BinomialBayesMixedGLM
df = pd.DataFrame(rows); df['condition'] = pd.Categorical(df['condition'], categories=COND)
glmm = {}
for y in ('target_first_strict', 'strict_valid'):
    md = BinomialBayesMixedGLM.from_formula(f'{y} ~ C(condition)', {'query': '0 + C(query_id)', 'block': '0 + C(block_id)'}, df)
    f = md.fit_vb(); names = md.exog_names
    glmm[y] = {n: dict(log_odds=float(f.fe_mean[i]), sd=float(f.fe_sd[i]), odds_ratio=float(math.exp(f.fe_mean[i])),
                       ci95_or=[float(math.exp(f.fe_mean[i] - 1.96 * f.fe_sd[i])), float(math.exp(f.fe_mean[i] + 1.96 * f.fe_sd[i]))]) for i, n in enumerate(names)}
res['glmm_variational_bayes'] = glmm
json.dump(res, open(f'{OUT}/study1_offline_r2.json', 'w'), indent=1)
print(json.dumps({k: res[k] for k in ('lexical', 'overlap', 'block_counts', 'rank23_relevant_share', 'levels')}, indent=1))
print(json.dumps(res['malformed'], indent=1)[:3500])
for k, v in con.items(): print(k, {a: (round(b, 4) if isinstance(b, float) else b) for a, b in v.items()})
print(json.dumps(glmm, indent=1))
