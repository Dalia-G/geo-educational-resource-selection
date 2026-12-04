"""Revision schedules. Original 648-request order and label mappings are reused unchanged.
M2/M3: each block's padded_baseline request is inserted at a seeded random position within that block (5 per block, 810).
M1 (Nemotron, already run on the 4 original conditions): baseline re-run + padded_baseline, seeded order within block (324)."""
import csv, random, os, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEED = 20261202
rows = list(csv.DictReader(open(os.path.join(ROOT, "plan/api_execution_schedule.csv"), encoding="utf-8-sig")))
blocks = []
for r in rows:
    if not blocks or blocks[-1][0] != r["block_id"]: blocks.append((r["block_id"], []))
    blocks[-1][1].append(r)
def mk(block, cond, src):
    return {"block_id": block, "query_id": src["query_id"], "repetition": src["repetition"], "condition": cond,
            "request_id": f"{block}__{cond}"}
def write(name, sched):
    for i, s in enumerate(sched, 1): s["sequence"] = i
    with open(os.path.join(ROOT, "plan", name), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["sequence", "request_id", "block_id", "query_id", "repetition", "condition"]); w.writeheader(); w.writerows(sched)
    print(name, len(sched))
rng = random.Random(SEED)
five = []
for b, rs in blocks:
    seq = [mk(b, r["condition"], r) for r in rs]
    seq.insert(rng.randrange(len(seq) + 1), mk(b, "padded_baseline", rs[0]))
    five += seq
write("schedule_5cond_810.csv", five)
rng = random.Random(SEED + 1)
two = []
for b, rs in blocks:
    seq = [mk(b, "baseline", rs[0]), mk(b, "padded_baseline", rs[0])]
    rng.shuffle(seq); two += seq
write("schedule_nemotron_324.csv", two)
