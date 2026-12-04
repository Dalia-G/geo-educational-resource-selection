#!/bin/bash
# Probe MiniMax every 10 min with a tiny non-study prompt; after 3 consecutive fast (<40 s, study-size technical prompt, HTTP 200) probes, launch a fresh M2 run (2 shards).
cd "$(dirname "$0")/.."; H="$1"; ok=0
while true; do
  r=$(pplx credentials run "$H" -- python3 -c "
import sys,time,csv; sys.argv=['x']; sys.path.insert(0,'scripts'); import run_revision as R
row=dict(list(csv.DictReader(open('plan/schedule_5cond_810.csv')))[0]); b=R.body(row,'minimaxai/minimax-m3.1-flash',{'chat_template_kwargs':{'enable_thinking':False}})
t=time.time()
try:
  r=R.client(110).post(R.URL,json=b); print(r.status_code, round(time.time()-t,1))
except Exception as e: print('EXC', round(time.time()-t,1))" 2>&1 | tail -n 1)
  echo "$(date -u +%FT%TZ) $r" >> runs/probe_M2.log
  set -- $r
  if [ "$1" = "200" ] && [ "$(echo "$2 < 40" | bc)" = "1" ]; then ok=$((ok+1)); else ok=0; fi
  if [ $ok -ge 3 ]; then
    python3 - <<'PY'
import csv
rows=list(csv.DictReader(open('plan/schedule_5cond_810.csv')))
for k in range(2):
    with open(f'plan/shard2_M2_{k}.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows[k::2])
PY
    echo "$(date -u +%FT%TZ) LAUNCH M2 fresh run" >> runs/probe_M2.log
    for k in 0 1; do (set -m; nohup scripts/drive.sh "$H" minimaxai/minimax-m3.1-flash M2_minimax shard2_M2_$k.csv > runs/drive_M2_$k.log 2>&1 &); done
    exit 0
  fi
  sleep 600
done
