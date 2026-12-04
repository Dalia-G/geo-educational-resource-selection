"""Exploratory (post hoc) decomposition for M4_step: output truncation at the frozen max_tokens=2048 limit.
(1) paired contrasts with truncation (finish_reason == 'length') as the outcome;
(2) success contrasts restricted to (query, rep) pairs in which neither output was truncated.
Same paired block-permutation and bootstrap method as the primary analysis."""
import glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analyze_revision as A
tag = sys.argv[1] if len(sys.argv) > 1 else "M4_step"
rows = A.load_new(tag)
import inspect
_src = inspect.getsource(A.contrast).replace("blocks.append(sum(qd) / len(qd))", "if qd: blocks.append(sum(qd) / len(qd))").replace("blocks[rng.randrange(18)] for _ in range(18)) / 18", "blocks[rng.randrange(len(blocks))] for _ in range(len(blocks))) / len(blocks)").replace("d = sum(blocks) / 18", "d = sum(blocks) / len(blocks)").replace("nonzero_blocks=len(nz),", "nonzero_blocks=len(nz), blocks_used=len(blocks),")
_ns = dict(vars(A)); exec(_src, _ns); contrast = _ns["contrast"]  # identical method; queries with no eligible pair are dropped
trunc, succ_complete, desc = {}, {}, {}
for r in rows:
    if r["status"] != "response": continue
    rid = f'{r["query_id"]}__rep{r["rep"]}__{r["condition"]}'
    att = sorted(glob.glob(os.path.join(A.ROOT, "runs", tag, rid + "__attempt_*.json")))[-1]
    fr = json.load(open(att))["response"]["choices"][0].get("finish_reason")
    k = (r["query_id"], r["condition"], r["rep"]); t = int(fr == "length")
    trunc[k] = t
    if not t: succ_complete[k] = r["success"]
    d = desc.setdefault(r["condition"], dict(received=0, truncated=0, complete=0, success_complete=0))
    d["received"] += 1; d["truncated"] += t
    if not t: d["complete"] += 1; d["success_complete"] += r["success"]
out = {"descriptive": desc, "truncation_contrasts": {}, "success_given_complete_contrasts": {}}
for name, c in (("truncation_contrasts", trunc), ("success_given_complete_contrasts", succ_complete)):
    prim = {g: contrast(c, "baseline", c, g) for g in A.GEO}; A.holm(prim)
    ln = {"padded_vs_baseline": contrast(c, "baseline", c, "padded_baseline"), "full_vs_padded": contrast(c, "padded_baseline", c, "full_geo")}; A.holm(ln)
    out[name] = {"primary_geo_vs_baseline": prim, "length_contrasts": ln}
json.dump(out, open(os.path.join(A.ROOT, f"analysis/sensitivity_truncation_{tag}.json"), "w"), indent=1)
for k, v in desc.items(): print(k, v)
for name in ("truncation_contrasts", "success_given_complete_contrasts"):
    print("==", name)
    for d in out[name].values():
        for k, v in d.items(): print(" ", k, f"{v['diff_pp']:+.2f} ci95 {v['ci95'][0]:+.2f},{v['ci95'][1]:+.2f} ci90 {v['ci90'][0]:+.2f},{v['ci90'][1]:+.2f} p={v['p']:.4f} holm={v['holm_p']:.4f} eq={v['equivalent_10pp']}")
