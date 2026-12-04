"""Revision runner (reviewer round 1). Reuses the Study 1 system prompt, decoding settings, queries,
relevance labels, label mappings, and the Study 1 scoring function `assess` (imported unchanged from
run_api_main.py). Only the model name differs; one added condition (padded_baseline).
Retry policy identical to Study 1: up to 3 identical transport retries (15/30/60 s), no content repair,
fatal (non-transient) HTTP errors stop the run. Every attempt is archived."""
import argparse, csv, hashlib, json, os, sys, time
from datetime import datetime, timezone
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plan")); sys.path.insert(0, "/home/user/workspace/study2/scripts")
from run_api_main import assess          # Study 1 scoring, unchanged
from http_client import client
URL = "https://integrate.api.nvidia.com/v1/chat/completions"
CONDS = ["baseline", "entity_structure_geo", "faq_geo", "full_geo", "padded_baseline"]
def now(): return datetime.now(timezone.utc).isoformat()
def sha(b): return hashlib.sha256(b).hexdigest()
def save(p, d):
    t = p.with_name(p.name + ".tmp"); t.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8"); t.replace(p)
def rcsv(p): return list(csv.DictReader(open(p, encoding="utf-8-sig")))
prompt = (ROOT / "plan/system_prompt.txt").read_text(encoding="utf-8")
assert sha(prompt.encode()) == "3810ba519d35aa861adea697418b9675945d93f9663153f2b401f84224aeca01", "prompt hash"
mappings = json.loads((ROOT / "plan/api_label_mappings.json").read_text(encoding="utf-8-sig"))
q = rcsv(ROOT / "plan/main_study_query_set.csv")
queries = {r["query_id"].strip(): r["query_text"].strip() for r in q}
targets = {r["query_id"].strip(): r["primary_doc_id"].strip() for r in q}
grades = {(r["query_id"].strip(), r["doc_id"].strip()): int(r["relevance_0_to_3"]) for r in rcsv(ROOT / "plan/evaluation_labels.csv")}
docs = {c: {p.name[:7]: p.read_text(encoding="utf-8-sig") for p in sorted((ROOT / "corpus" / c).glob("*.md"))} for c in CONDS}
assert len(queries) == 54 and len(grades) == 972 and all(len(v) == 18 for v in docs.values())
def body(row, model, params):
    mp = mappings[row["block_id"]]
    res = "\n\n".join(f'<resource id="{rid}">\n{docs[row["condition"]][d]}\n</resource>' for rid, d in mp.items())
    user = "EDUCATIONAL QUERY\n" + queries[row["query_id"]] + "\n\nRESOURCES\n" + res
    b = {"model": model, "messages": [{"role": "system", "content": prompt}, {"role": "user", "content": user}],
         "temperature": 1, "top_p": 0.95, "max_tokens": 2048, "stream": False}
    b.update(params); return b
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--model"); ap.add_argument("--tag"); ap.add_argument("--schedule")
    ap.add_argument("--params", default='{"chat_template_kwargs": {"enable_thinking": false}}'); ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args(); params = json.loads(a.params)
    sched = rcsv(ROOT / "plan" / a.schedule); out = ROOT / "runs" / a.tag; out.mkdir(parents=True, exist_ok=True)
    meta = {"model": a.model, "schedule": a.schedule, "schedule_sha256": sha((ROOT / "plan" / a.schedule).read_bytes()), "params": params,
            "runner_sha256": sha(Path(__file__).read_bytes())}
    mp = out / "run_meta.json"
    if mp.exists():
        old = json.loads(mp.read_text())
        if old["params"] != params or old["model"] != a.model: sys.exit("params/model changed")
        vers = old.setdefault("runner_versions", [old["runner_sha256"]])
        if meta["runner_sha256"] not in vers: vers.append(meta["runner_sha256"]); save(mp, old)
    else: save(mp, dict(meta, started_utc=now(), runner_versions=[meta["runner_sha256"]]))
    budget = float(os.environ.get("RUN_BUDGET_SECONDS", "0")); t_start = time.monotonic()
    s = client(240); last = 0; done = 0
    for row in sched:
        rid = row["request_id"]; rp = out / f"{rid}__result.json"
        if rp.exists(): continue
        if a.limit and done >= a.limit: break
        if budget and time.monotonic() - t_start > budget: print("budget reached; clean exit"); return
        b = body(row, a.model, params); h = sha(json.dumps(b, sort_keys=True).encode())
        rq = out / f"{rid}__request.json"
        if rq.exists() and json.loads(rq.read_text())["request_sha256"] != h: sys.exit("saved request differs: " + rid)
        save(rq, {"schedule": row, "request_sha256": h, "request": b})
        prior = [json.loads(f.read_text()) for f in out.glob(f"{rid}__attempt_*.json")]
        counted = [x for x in prior if x["status"] in ("response", "transient_error")]
        ok = False
        for att in range(len(counted) + 1, 5):
            time.sleep(max(0, 5 - (time.monotonic() - last))); last = time.monotonic()
            rec = {"request_id": rid, "attempt": att, "started_utc": now()}
            try:
                r = s.post(URL, json=b); rec["http_status"] = r.status_code
                if r.status_code == 200:
                    rec.update(status="response", response=r.json())
                else:
                    tr = r.status_code in (408, 429) or 500 <= r.status_code <= 599
                    rec.update(status="transient_error" if tr else "fatal_error", body=r.text[:2000])
            except Exception as e:
                rec.update(status="transient_error", error=f"{type(e).__name__}: {e}"[:500])
            rec["finished_utc"] = now()
            if rec["status"] == "fatal_error" and rec.get("http_status") == 403 and not rec.get("body", "").strip():
                # empty-body 403 from the credential proxy = expired session grant, not an API decision; not counted as an attempt
                n = len(list(out.glob(f"{rid}__proxy_denied_*.json"))) + 1
                save(out / f"{rid}__proxy_denied_{n}.json", dict(rec, status="proxy_session_expired")); print("proxy session expired; clean exit"); return
            fn = out / f"{rid}__attempt_{att}.json"
            if fn.exists(): fn = out / f"{rid}__attempt_{att}_dup{int(time.time())}.json"
            save(fn, rec)
            if rec["status"] == "fatal_error": sys.exit(f"FATAL {rid} {rec['http_status']} {rec['body'][:300]}")
            if rec["status"] == "response":
                raw = rec["response"]; m = assess(raw, mappings[row["block_id"]], docs[row["condition"]], grades, row["query_id"], targets[row["query_id"]])
                save(rp, {"schedule": row, "status": "response", "attempt": att, "metrics": m, "usage": raw.get("usage"), "returned_model": raw.get("model")})
                print(f"[{row['sequence']}] {rid} ok={m['first_selection_success']} usable={m['selection_usable']} {m['issues'][:2]}", flush=True)
                ok = True; break
            if att < 4: time.sleep((15, 30, 60)[att - 1])
        if not ok:
            save(rp, {"schedule": row, "status": "transport_exhausted", "attempts": 4}); print(f"[{row['sequence']}] {rid} EXHAUSTED", flush=True)
        done += 1
    n = len(list(out.glob("*__result.json"))); print("results", n, "/", len(sched))
if __name__ == "__main__": main()
