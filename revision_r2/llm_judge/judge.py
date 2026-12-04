"""LLM evaluator for explanation grounding (revision round 2). Judge model stepfun-ai/step-5-preview (StepFun; a different
family from Nemotron 3 Ultra, whose outputs are judged), temperature 0, reasoning left at the endpoint default, strict JSON schema. Same four dimensions and rubric as the human audit, plus
the scope of unsupported claims. Inputs: query, exact model output, and the 18 resource descriptions as shown.
Validated afterwards against the first reviewer's ratings (all 648) and the second rater's subset."""
import csv, json, os, sys, time, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from http_client import client
from datetime import datetime, timezone
B = '/home/user/workspace/revision_r1'; R = '/home/user/workspace/repo'; OUT = f'{B}/llm_judge/runs'
MODEL = 'stepfun-ai/step-5-preview'; URL = 'https://integrate.api.nvidia.com/v1/chat/completions'
met = list(csv.DictReader(open(f'{R}/per_response_metrics.csv', encoding='utf-8-sig')))
raw = {r['request_id']: r for r in csv.DictReader(open(f'{R}/refusal_review_all_648_reviewed_utf8.csv', encoding='utf-8-sig'))}
qs = {r['query_id']: r for r in csv.DictReader(open(f'{B}/plan/main_study_query_set.csv', encoding='utf-8-sig'))}
maps = json.load(open(f'{B}/plan/api_label_mappings.json'))
docs = {c: {f'DOC_{i:03d}': open(f'{B}/corpus/{c}/DOC_{i:03d}_{c}.md', encoding='utf-8-sig').read() for i in range(1, 19)} for c in ('baseline', 'entity_structure_geo', 'faq_geo', 'full_geo')}
SYS = """You are auditing whether a course-recommendation explanation is grounded in the resource descriptions supplied to the system that wrote it. Use only the supplied descriptions; do not use outside knowledge.
Rate four dimensions as pass, fail, or uncertain.
claim_support: pass only if every substantive claim in the explanation, including claims about lower-ranked resources, is supported by the supplied descriptions. Claims about prerequisites, level, sequencing, or content that the descriptions do not state are unsupported.
claim_support_scope: if claim_support is fail, state whether the unsupported claims concern the first-ranked resource only (target_only), other resources only (other_only), or both; otherwise not_applicable.
no_contradiction: fail if any claim conflicts with the supplied descriptions. A claim merely absent from the descriptions is unsupported, not contradicted.
evidence_support: pass if the quoted excerpts support the recommendation.
query_responsiveness: pass if the answer addresses the query.
If the output is not valid JSON, rate its readable content. Give a one-sentence rationale."""
PF = {'type': 'string', 'enum': ['pass', 'fail', 'uncertain']}
SCHEMA = {'type': 'object', 'additionalProperties': False, 'required': ['claim_support', 'claim_support_scope', 'no_contradiction', 'evidence_support', 'query_responsiveness', 'rationale'],
          'properties': {'claim_support': PF, 'claim_support_scope': {'type': 'string', 'enum': ['not_applicable', 'target_only', 'other_only', 'both']},
                         'no_contradiction': PF, 'evidence_support': PF, 'query_responsiveness': PF, 'rationale': {'type': 'string'}}}
def body(m):
    mp = maps[m['block_id']]; res = '\n\n'.join(f'[{lab}]\n{docs[m["condition"]][d]}' for lab, d in sorted(mp.items()))
    u = f'QUERY:\n{qs[m["query_id"]]["query_text"]}\n\nRESOURCE DESCRIPTIONS:\n{res}\n\nEXPLANATION TO AUDIT (exact output):\n{raw[m["request_id"]]["exact_original_content"]}'
    return {'model': MODEL, 'temperature': 0, 'max_tokens': 8192, 'messages': [{'role': 'system', 'content': SYS}, {'role': 'user', 'content': u}],
            'response_format': {'type': 'json_schema', 'json_schema': {'name': 'audit', 'strict': True, 'schema': SCHEMA}}}
k, n = int(sys.argv[1]), int(sys.argv[2]); budget = float(os.environ.get('RUN_BUDGET_SECONDS', '500')); t0 = time.monotonic()
http = client(240)
# Priority order (revision round 2): the 162 outputs of the second-rater subset first, then the remaining 486.
_sr = [r['request_id'] for r in csv.DictReader(open(f'{B}/second_rater/key_do_not_open/second_rater_key.csv', encoding='utf-8-sig'))]
_rank = {rid: i for i, rid in enumerate(_sr)}
ORDER = sorted(met, key=lambda x: (_rank.get(x['request_id'], 10**6), x['request_id']))
for m in ORDER[k::n]:
    if time.monotonic() - t0 > budget: print('budget reached', flush=True); break
    p = f'{OUT}/{m["request_id"]}.json'
    if os.path.exists(p): continue
    b = body(m)
    for a in range(1, 5):
        s = time.monotonic()
        try:
            r = http.post(URL, json=b); st = r.status_code
            if st == 200:
                c = r.json()['choices'][0]['message']['content']; v = json.loads(c)
                json.dump({'request_id': m['request_id'], 'model': MODEL, 'utc': datetime.now(timezone.utc).isoformat(), 'attempt': a, 'elapsed': time.monotonic() - s,
                           'request_sha256': hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest(), 'rating': v, 'raw': r.json()}, open(p, 'w'))
                print(m['request_id'], v['claim_support'], round(time.monotonic() - s), flush=True); break
            print(m['request_id'], 'http', st, flush=True)
        except Exception as e: print(m['request_id'], 'err', type(e).__name__, str(e)[:100], flush=True)
        time.sleep(10 * a)
