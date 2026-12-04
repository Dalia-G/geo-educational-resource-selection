#!/bin/bash
cd "$(dirname "$0")"; H="$1"; K="$2"; N="$3"
while [ "$(ls runs/*.json 2>/dev/null | wc -l)" -lt 648 ]; do
  RUN_BUDGET_SECONDS=1500 pplx credentials run "$H" -- python3 -u judge.py $K $N >> logs/judge_$K.log 2>&1 || sleep 20
  if tail -n 1 logs/judge_$K.log | grep -qv "budget reached" && [ "$(python3 -c "import csv;print(1)")" ]; then
    left=$(python3 - <<P
import csv,os
m=[r["request_id"] for r in csv.DictReader(open("/home/user/workspace/repo/per_response_metrics.csv",encoding="utf-8-sig"))]
print(sum(not os.path.exists(f'runs/{x}.json') for x in m))
P
); [ "$left" = "0" ] && break
  fi
done; echo DONE
