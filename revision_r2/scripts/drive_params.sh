#!/bin/bash
# Usage: drive_params.sh HANDLE MODEL TAG SCHEDULE PARAMS_JSON_FILE
cd "$(dirname "$0")/.."
H="$1"; M="$2"; T="$3"; S="$4"; P="$(cat "$5")"
while true; do
  python3 scripts/fix_proxy_denials.py runs/$T >/dev/null
  left=$(python3 -c "
import csv,os; rows=list(csv.DictReader(open('plan/$S')))
print(sum(not os.path.exists(f'runs/$T/'+r['request_id']+'__result.json') for r in rows))")
  [ "$left" -eq 0 ] && { echo "ALL DONE $S $(date -u)"; exit 0; }
  RUN_BUDGET_SECONDS=540 pplx credentials run "$H" -- python3 scripts/run_revision.py --model "$M" --tag "$T" --schedule "$S" --params "$P" > runs/.last_${T}_$S.log 2>&1
  cat runs/.last_${T}_$S.log
  if grep -q "^FATAL" runs/.last_${T}_$S.log && ! grep -q "FATAL .* 403 $" runs/.last_${T}_$S.log; then echo "STOP non-proxy fatal"; exit 1; fi
  sleep 5
done
