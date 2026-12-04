"""Prespecified rule (fixed before any Run B request): for each query, the designated competitor is the non-target
resource that appeared most often in the top-3 rankings of the Study 2 baseline responses for that query (3 repetitions
x 2 models = 6 responses). Ties: more first-place appearances; then higher BM25 score (k1=1.2, b=0.75) of its baseline
text against the query; then lower DOC id."""
import json, glob, csv, math, re, collections, os
S2 = "/home/user/workspace/study2"
q = {r['query_id']: r for r in csv.DictReader(open(f"{S2}/source/main_study_query_set.csv", encoding='utf-8-sig'))}
docs = {f"DOC_{i:03d}": open(f"{S2}/corpus/baseline/DOC_{i:03d}_baseline.md", encoding='utf-8-sig').read() for i in range(1, 49)}
tok = lambda t: re.findall(r"[a-z0-9]+", t.lower())
D = {d: tok(t) for d, t in docs.items()}; N = len(D); avg = sum(map(len, D.values())) / N
df = collections.Counter(w for t in D.values() for w in set(t))
def bm25(query, d, k1=1.2, b=0.75):
    tf = collections.Counter(D[d]); s = 0
    for w in tok(query):
        if w in tf: s += math.log(1 + (N - df[w] + .5) / (df[w] + .5)) * tf[w] * (k1 + 1) / (tf[w] + k1 * (1 - b + b * len(D[d]) / avg))
    return s
top3 = collections.defaultdict(collections.Counter); first = collections.defaultdict(collections.Counter)
for f in glob.glob(f"{S2}/runs/M*/*__baseline__result.json"):
    r = json.load(open(f))
    if r['status'] != 'response': continue
    qid = r['schedule']['query_id']; tgt = r['schedule']['target_doc_id']; rd = r['metrics'].get('ranked_doc_ids') or []
    for i, d in enumerate(rd):
        if d != tgt: top3[qid][d] += 1; first[qid][d] += (i == 0)
out = []
for qid in sorted(q):
    tgt = q[qid]['primary_doc_id']
    cands = sorted(top3[qid], key=lambda d: (-top3[qid][d], -first[qid][d], -bm25(q[qid]['query_text'], d), d))
    c = cands[0]
    out.append(dict(query_id=qid, target_doc_id=tgt, competitor_doc_id=c, top3_count=top3[qid][c], first_count=first[qid][c],
                    bm25=round(bm25(q[qid]['query_text'], c), 3), n_candidates=len(cands)))
w = csv.DictWriter(open("plan/designated_competitors.csv", "w", newline=''), fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
dep = {r['doc_id']: r['department_group'] for r in csv.DictReader(open(f"{S2}/corpus/document_departments.csv"))}
print(len(out), "same-dept:", sum(dep[o['competitor_doc_id']] == dep[o['target_doc_id']] for o in out),
      "distinct competitors:", len({o['competitor_doc_id'] for o in out}), "mean top3:", sum(o['top3_count'] for o in out) / len(out),
      "queries with competitor first >=1:", sum(o['first_count'] > 0 for o in out))
