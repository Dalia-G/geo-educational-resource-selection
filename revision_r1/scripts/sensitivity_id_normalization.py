"""Exploratory sensitivity analysis (post hoc, added after outcomes were observed; not part of the frozen protocol).
Re-scores archived M3 responses with the unchanged Study 1 `assess` function after a single normalization:
one-digit resource labels in `ranked_resource_ids` (e.g., "R4") are zero-padded to the presented format ("R04").
No other change is made; malformed JSON and non-label strings (e.g., "R7.012") remain failures."""
import json, glob, os, re, sys, csv
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plan")); sys.path.insert(0, str(ROOT / "scripts"))
from run_api_main import assess
CONDS = ["baseline", "entity_structure_geo", "faq_geo", "full_geo", "padded_baseline"]
rc = lambda p: list(csv.DictReader(open(p, encoding="utf-8-sig")))
mappings = json.loads((ROOT / "plan/api_label_mappings.json").read_text(encoding="utf-8-sig"))
q = rc(ROOT / "plan/main_study_query_set.csv"); targets = {r["query_id"].strip(): r["primary_doc_id"].strip() for r in q}
grades = {(r["query_id"].strip(), r["doc_id"].strip()): int(r["relevance_0_to_3"]) for r in rc(ROOT / "plan/evaluation_labels.csv")}
docs = {c: {p.name[:7]: p.read_text(encoding="utf-8-sig") for p in sorted((ROOT / "corpus" / c).glob("*.md"))} for c in CONDS}
def run(tag):
    out = []
    for f in sorted(glob.glob(str(ROOT / "runs" / tag / "*__result.json"))):
        r = json.load(open(f)); s = r["schedule"]; m = r["metrics"]
        att = json.load(open(f.replace("__result", f"__attempt_{r['attempt']}" if isinstance(r.get("attempt"), int) else "__attempt_1")))
        raw = att["response"]; changed = False
        try:
            o = json.loads(raw["choices"][0]["message"]["content"])
            ids = o.get("ranked_resource_ids")
            if isinstance(ids, list):
                new = [re.sub(r"^R(\d)$", r"R0\1", i.strip()) if isinstance(i, str) else i for i in ids]
                if new != ids:
                    o["ranked_resource_ids"] = new; changed = True
                    raw = json.loads(json.dumps(raw)); raw["choices"][0]["message"]["content"] = json.dumps(o)
        except Exception: pass
        m2 = assess(raw, mappings[s["block_id"]], docs[s["condition"]], grades, s["query_id"], targets[s["query_id"]]) if changed else m
        out.append(dict(request_id=s["request_id"], condition=s["condition"], normalized=changed,
                        success_frozen=m["first_selection_success"], success_normalized=m2["first_selection_success"],
                        usable_normalized=m2["selection_usable"]))
    return out
if __name__ == "__main__":
    tag = sys.argv[1] if len(sys.argv) > 1 else "M3_bolt"; short = tag.split("_")[0]
    rows = run(tag)
    with open(ROOT / f"analysis/sensitivity_id_normalization_{short}.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, rows[0].keys()); w.writeheader(); w.writerows(rows)
    for c in CONDS:
        rs = [r for r in rows if r["condition"] == c]
        print(c, sum(r["success_frozen"] for r in rs), sum(r["success_normalized"] for r in rs), sum(r["normalized"] for r in rs))
