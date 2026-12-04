"""Contrasts for the exploratory ID-normalization sensitivity analysis (same paired method as the primary analysis)."""
import csv, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze_revision as A
short = sys.argv[1] if len(sys.argv) > 1 else "M3"
rows = list(csv.DictReader(open(os.path.join(A.ROOT, f"analysis/sensitivity_id_normalization_{short}.csv"))))
c = {}
for r in rows:
    qid, rep, cond = r["request_id"].split("__")[0], r["request_id"].split("__")[1][-1], r["condition"]
    c[(qid, cond, rep)] = int(r["success_normalized"])
prim = {g: A.contrast(c, "baseline", c, g) for g in A.GEO}; A.holm(prim)
ln = {"padded_vs_baseline": A.contrast(c, "baseline", c, "padded_baseline"), "full_vs_padded": A.contrast(c, "padded_baseline", c, "full_geo")}; A.holm(ln)
json.dump({"primary_geo_vs_baseline": prim, "length_contrasts": ln}, open(os.path.join(A.ROOT, f"analysis/sensitivity_id_normalization_{short}_contrasts.json"), "w"), indent=1)
for d in (prim, ln):
    for k, v in d.items(): print(k, f"{v['diff_pp']:+.2f} ci95 {v['ci95'][0]:+.2f},{v['ci95'][1]:+.2f} ci90 {v['ci90'][0]:+.2f},{v['ci90'][1]:+.2f} p={v['p']:.4f} holm={v['holm_p']:.4f}")
