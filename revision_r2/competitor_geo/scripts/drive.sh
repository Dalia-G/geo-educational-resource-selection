#!/bin/bash
# Usage: drive.sh HANDLE MODEL_LABEL K N  -- restarts the runner within credential-grant limits until the shard is complete.
cd "$(dirname "$0")/.."; H="$1"; M="$2"; K="$3"; N="$4"; mkdir -p logs
for i in $(seq 1 200); do
  SHARD_K=$K SHARD_N=$N RUN_BUDGET_SECONDS=500 pplx credentials run "$H" -- python3 scripts/run_competitor.py $M >> logs/run_${M}_${K}.log 2>&1 || sleep 30
  if tail -n 20 logs/run_${M}_${K}.log | grep -q '^STOP:'; then echo "STOP $(date -u)"; exit 1; fi
  if tail -n 3 logs/run_${M}_${K}.log | grep -q '^Finished' && ! tail -n 5 logs/run_${M}_${K}.log | grep -q 'budget reached'; then echo "DONE $(date -u)"; exit 0; fi
done
