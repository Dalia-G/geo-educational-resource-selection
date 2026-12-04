#!/bin/bash
cd "$(dirname "$0")/.."
for t in M2_minimax M4_step; do
python3 - "$t" <<'PY'
import json,glob,collections,sys
t=sys.argv[1]
c=collections.Counter(json.load(open(f))['status'] for f in glob.glob(f'runs/{t}/*__result.json'))
a=collections.Counter(json.load(open(f)).get('http_status') for f in glob.glob(f'runs/{t}/*__attempt_*.json'))
print(t, sum(c.values()), dict(c), 'attempt codes', dict(a))
PY
done
