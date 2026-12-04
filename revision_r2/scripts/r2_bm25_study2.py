"""Revision round 2: BM25 and TF-IDF lexical baselines on the Study 2 corpus (48 resources, baseline form), per Reviewer 3."""
import csv, json, re, glob, os
from rank_bm25 import BM25Okapi
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
S2 = '/home/user/workspace/study2/corpus'
qs = list(csv.DictReader(open('plan/main_study_query_set.csv', encoding='utf-8-sig')))
dept = {r['doc_id']: r['department'] for r in csv.DictReader(open(f'{S2}/document_departments.csv', encoding='utf-8-sig'))} if os.path.exists(f'{S2}/document_departments.csv') else {}
out = {}
for c in ('baseline', 'entity_structure_geo', 'faq_geo', 'full_geo'):
    # target-only scenario: target in condition c, all others baseline
    base = {os.path.basename(f)[:7]: open(f, encoding='utf-8-sig').read() for f in sorted(glob.glob(f'{S2}/baseline/*.md'))}
    alt = {os.path.basename(f)[:7]: open(f, encoding='utf-8-sig').read() for f in sorted(glob.glob(f'{S2}/{c}/*.md'))}
    top_bm = top_tf = 0; same_dept_top = 0
    for q in qs:
        t = q['primary_doc_id']; d = dict(base); d[t] = alt[t]; ids = sorted(d)
        tok = lambda s: re.findall(r'[a-z0-9]+', s.lower())
        bm = BM25Okapi([tok(d[i]) for i in ids]); s = bm.get_scores(tok(q['query_text']))
        best = ids[max(range(len(ids)), key=lambda k: s[k])]; top_bm += best == t
        if best != t and dept.get(best) == dept.get(t): same_dept_top += 1
        tv = TfidfVectorizer(stop_words='english'); X = tv.fit_transform([d[i] for i in ids]); sc = cosine_similarity(tv.transform([q['query_text']]), X)[0]
        top_tf += ids[sc.argmax()] == t
    out[c] = {'n_docs': len(base), 'bm25_top1_target': int(top_bm), 'tfidf_top1_target': int(top_tf), 'bm25_nontarget_top_same_dept': same_dept_top}
json.dump(out, open('analysis_r2/study2_lexical_baselines.json', 'w'), indent=1); print(out)
