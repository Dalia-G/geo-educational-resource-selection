"""Revision R1 analysis (method identical to Study 1 analyze_api_primary.py; generalized to any contrast).
Transport-exhausted requests: excluded from the affected contrast (Study 1 policy), zero-outcome sensitivity reported."""
import csv, json, glob, itertools, random, os, math
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEED, B = 20261020, 20000
QUERIES = [f"Q{i:03d}_{s}" for i in range(1, 19) for s in "TLA"]
GEO = ["entity_structure_geo", "faq_geo", "full_geo"]
def load_new(tag):
    rows = []
    for f in glob.glob(os.path.join(ROOT, "runs", tag, "*__result.json")):
        r = json.load(open(f)); s = r["schedule"]; m = r.get("metrics", {})
        rows.append(dict(query_id=s["query_id"], rep=s["repetition"], condition=s["condition"], status=r["status"],
                         success=int(m.get("first_selection_success", 0)), usable=bool(m.get("selection_usable", False)),
                         hit1=int(m.get("target_hit_at_1", 0)), qf=m.get("quote_fidelity"), issues=m.get("issues", [])))
    return rows
def load_oct():
    rows = []
    for r in csv.DictReader(open(os.path.join(ROOT, "plan/per_response_metrics.csv"), encoding="utf-8-sig")):
        rows.append(dict(query_id=r["query_id"], rep=r["repetition"], condition=r["condition"], status=r["status"],
                         success=int(r["first_selection_success"]), usable=r["selection_usable"] == "True",
                         hit1=int(float(r.get("target_hit_at_1") or 0)), qf=r.get("quote_fidelity"), issues=json.loads(r.get("issues") or "[]")))
    return rows
def cells(rows, zero_missing=False):
    c = {}
    for r in rows:
        if r["status"] != "response" and not zero_missing: continue
        c[(r["query_id"], r["condition"], r["rep"])] = r["success"] if r["status"] == "response" else 0
    return c
def contrast(cA, a, cB, b):
    """difference b - a; paired on (query, rep) present in both"""
    blocks = []
    for i in range(1, 19):
        qd = []
        for s in "TLA":
            q = f"Q{i:03d}_{s}"; reps = [r for r in "123" if (q, a, r) in cA and (q, b, r) in cB]
            if reps: qd.append(sum(cB[q, b, r] - cA[q, a, r] for r in reps) / len(reps))
        blocks.append(sum(qd) / len(qd))
    nz = [x for x in blocks if abs(x) > 1e-12]; obs = abs(sum(blocks))
    p = sum(abs(sum(s * x for s, x in zip(sg, nz))) >= obs - 1e-12 for sg in itertools.product((-1, 1), repeat=len(nz))) / 2 ** len(nz)
    rng = random.Random(SEED)
    boot = sorted(sum(blocks[rng.randrange(18)] for _ in range(18)) / 18 for _ in range(B))
    pc = lambda pr: boot[int((len(boot) - 1) * pr)] + (boot[min(int((len(boot) - 1) * pr) + 1, len(boot) - 1)] - boot[int((len(boot) - 1) * pr)]) * ((len(boot) - 1) * pr - int((len(boot) - 1) * pr))
    d = sum(blocks) / 18
    return dict(diff_pp=100 * d, ci95=[100 * pc(.025), 100 * pc(.975)], ci90=[100 * pc(.05), 100 * pc(.95)], p=p,
                nonzero_blocks=len(nz), equivalent_10pp=(100 * pc(.05) > -10 and 100 * pc(.95) < 10))
def holm(res):
    ks = sorted(res, key=lambda k: res[k]["p"]); mx = 0
    for i, k in enumerate(ks):
        mx = max(mx, min(1, (len(ks) - i) * res[k]["p"])); res[k]["holm_p"] = mx
def summary(rows):
    out = {}
    for c in sorted({r["condition"] for r in rows}):
        rs = [r for r in rows if r["condition"] == c]; resp = [r for r in rs if r["status"] == "response"]; us = [r for r in resp if r["usable"]]
        out[c] = dict(n=len(rs), transport_exhausted=len(rs) - len(resp), success=sum(r["success"] for r in rs), usable=len(us),
                      malformed_json=sum("Response is not valid JSON" in r["issues"] for r in resp),
                      target_first_among_usable=sum(r["hit1"] for r in us),
                      quote_fail=sum(r["qf"] == "fail" for r in us))
    return out
WORDS = {}
for c in ["baseline"] + GEO + ["padded_baseline"]:
    for f in glob.glob(os.path.join(ROOT, "corpus", c, "*.md")):
        WORDS[(f.split("/")[-1][:7], c)] = len(open(f, encoding="utf-8-sig").read().split())
def lpm(rows, targets):
    """y ~ entity + faq + full + added_words/10 + query FE; CR1 SE clustered by resource."""
    rs = [r for r in rows if r["status"] == "response" and r["condition"] in ["baseline"] + GEO + ["padded_baseline"]]
    qidx = {q: i for i, q in enumerate(QUERIES)}
    X, y, g = [], [], []
    for r in rs:
        d = targets[r["query_id"]]; add = (WORDS[(d, r["condition"])] - WORDS[(d, "baseline")]) / 10
        fe = [0] * 54; fe[qidx[r["query_id"]]] = 1
        X.append([r["condition"] == k for k in GEO] + [add] + fe); y.append(r["success"]); g.append(r["query_id"][:4])
    X = np.array(X, float); y = np.array(y, float); n, k = X.shape
    XtXi = np.linalg.pinv(X.T @ X); b = XtXi @ X.T @ y; e = y - X @ b
    G = sorted(set(g)); meat = np.zeros((k, k))
    for gg in G:
        idx = [i for i, v in enumerate(g) if v == gg]; s = X[idx].T @ e[idx]; meat += np.outer(s, s)
    adj = len(G) / (len(G) - 1) * (n - 1) / (n - k)
    V = adj * XtXi @ meat @ XtXi; se = np.sqrt(np.diag(V))
    names = ["entity_structure", "faq", "full", "per_10_added_words"]
    return {nm: dict(coef_pp=100 * b[i], se_pp=100 * se[i], ci95_pp=[100 * (b[i] - 2.110 * se[i]), 100 * (b[i] + 2.110 * se[i])]) for i, nm in enumerate(names)}
def main():
    targets = {r["query_id"].strip(): r["primary_doc_id"].strip() for r in csv.DictReader(open(os.path.join(ROOT, "plan/main_study_query_set.csv"), encoding="utf-8-sig"))}
    R = {}
    oct_ = load_oct(); m1 = load_new("M1_nemotron")
    m1_rerun = [dict(r, condition="baseline_rerun") if r["condition"] == "baseline" else r for r in m1]
    models = {"M1_nemotron": oct_ + m1_rerun, "M2_minimax": load_new("M2_minimax"), "M3_bolt": load_new("M3_bolt"), "M4_step": load_new("M4_step")}
    for tag, rows in models.items():
        if not os.path.isdir(os.path.join(ROOT, "runs", tag)) or not rows:
            print("skip", tag, "(no completed run)"); continue
        c = cells(rows); cz = cells(rows, True); res = {"summary": summary(rows)}
        base_len = "baseline_rerun" if tag == "M1_nemotron" else "baseline"
        prim = {g: contrast(c, "baseline", c, g) for g in GEO}; holm(prim); res["primary_geo_vs_baseline"] = prim
        ln = {"padded_vs_baseline": contrast(c, base_len, c, "padded_baseline"), "full_vs_padded": contrast(c, "padded_baseline", c, "full_geo")}
        holm(ln); res["length_contrasts"] = ln
        res["length_contrasts_zero_missing"] = {"padded_vs_baseline": contrast(cz, base_len, cz, "padded_baseline"), "full_vs_padded": contrast(cz, "padded_baseline", cz, "full_geo")}
        if tag == "M1_nemotron":
            res["baseline_rerun_vs_october"] = contrast(c, "baseline", c, "baseline_rerun")
            lrows = [r for r in rows if r["condition"] != "baseline_rerun"]
        else: lrows = rows
        res["lpm_length_adjusted"] = lpm(lrows, targets)
        R[tag] = res
    json.dump(R, open(os.path.join(ROOT, "analysis", "revision_results.json"), "w"), indent=1)
    for t, r in R.items():
        print("==", t); [print(" ", k, v) for k, v in r["summary"].items()]
        for sec in ["primary_geo_vs_baseline", "length_contrasts"]:
            for k, v in r[sec].items(): print(" ", sec[:7], k, f"{v['diff_pp']:+.2f} ci95 {v['ci95'][0]:+.2f},{v['ci95'][1]:+.2f} ci90 {v['ci90'][0]:+.2f},{v['ci90'][1]:+.2f} p={v['p']:.3f} holm={v['holm_p']:.3f} eq={v['equivalent_10pp']}")
        if "baseline_rerun_vs_october" in r: print("  rerun", r["baseline_rerun_vs_october"])
        print("  lpm", {k: round(v["coef_pp"], 2) for k, v in r["lpm_length_adjusted"].items()})
if __name__ == "__main__": main()
