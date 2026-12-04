"""Second-rater package (revision round 2, Reviewer 2 comment 1 and Reviewer 3 audit comment).
Stratified random 25% subset of the 648 Study 1 outputs (162 items): 41/41/40/40 per condition, and within each
condition proportional across the three query formulations. Seed 20261204. Items are renumbered (SR001-SR162) in a
fresh random order; condition labels, target identities, automated scores, and the first reviewer's ratings are withheld.
Each item has a review page showing the query, the exact model output, and the 18 resource descriptions exactly as shown
to the model (R01-R18). The key file linking SR IDs to requests must not be opened by the second rater."""
import csv, json, random, html, os, collections
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation
R = '/home/user/workspace/repo'; OUT = 'second_rater'; os.makedirs(f'{OUT}/review_pages', exist_ok=True); os.makedirs(f'{OUT}/key_do_not_open', exist_ok=True)
rng = random.Random(20261204)
met = list(csv.DictReader(open(f'{R}/per_response_metrics.csv', encoding='utf-8-sig')))
raw = {r['request_id']: r for r in csv.DictReader(open(f'{R}/refusal_review_all_648_reviewed_utf8.csv', encoding='utf-8-sig'))}
qs = {r['query_id']: r for r in csv.DictReader(open('plan/main_study_query_set.csv', encoding='utf-8-sig'))}
maps = json.load(open('plan/api_label_mappings.json'))
look = {r['request_id']: r['audit_id'] for r in csv.DictReader(open(f'{R}/audit_lookup.csv', encoding='utf-8-sig'))}
docs = {c: {f'DOC_{i:03d}': open(f'corpus/{c}/DOC_{i:03d}_{c}.md', encoding='utf-8-sig').read() for i in range(1, 19)} for c in ('baseline', 'entity_structure_geo', 'faq_geo', 'full_geo')}
quota = {'baseline': 41, 'entity_structure_geo': 41, 'faq_geo': 40, 'full_geo': 40}
pick = []
for c, n in quota.items():
    pool = [m for m in met if m['condition'] == c]; bytype = collections.defaultdict(list)
    for m in pool: bytype[qs[m['query_id']]['query_type']].append(m)
    per = {t: n // 3 for t in bytype}
    for t in sorted(bytype)[: n - sum(per.values())]: per[t] += 1
    for t in sorted(bytype): pick += rng.sample(sorted(bytype[t], key=lambda m: m['request_id']), per[t])
rng.shuffle(pick)
key = []
for i, m in enumerate(pick, 1):
    sid = f'SR{i:03d}'; rid = m['request_id']; mp = maps[m['block_id']]
    res = ''.join(f'<h3>{lab}</h3><pre>{html.escape(docs[m["condition"]][d])}</pre>' for lab, d in sorted(mp.items()))
    page = f'''<!doctype html><html><head><meta charset="utf-8"><title>{sid}</title><style>body{{font-family:Georgia,serif;max-width:900px;margin:2em auto;line-height:1.45}}pre{{white-space:pre-wrap;background:#f6f6f6;padding:.6em;border:1px solid #ddd}}</style></head><body>
<h1>{sid}</h1><h2>Query</h2><p>{html.escape(qs[m["query_id"]]["query_text"])}</p><h2>Model output (exact)</h2><pre>{html.escape(raw[rid]["exact_original_content"])}</pre>
<h2>Resource descriptions supplied to the model</h2>{res}</body></html>'''
    open(f'{OUT}/review_pages/{sid}.html', 'w', encoding='utf-8').write(page)
    key.append(dict(second_rater_id=sid, request_id=rid, first_rater_audit_id=look.get(rid, ''), condition=m['condition'], query_type=qs[m['query_id']]['query_type'], block_id=m['block_id']))
w = csv.DictWriter(open(f'{OUT}/key_do_not_open/second_rater_key.csv', 'w', newline=''), fieldnames=list(key[0])); w.writeheader(); w.writerows(key)
wb = Workbook(); ws = wb.active; ws.title = 'Ratings'
hdr = ['item_id', 'review_page', 'claim_support', 'claim_support_scope', 'no_contradiction', 'evidence_support', 'query_responsiveness', 'rationale', 'rater_initials', 'date']
ws.append(hdr)
for k in key: ws.append([k['second_rater_id'], f'review_pages/{k["second_rater_id"]}.html'] + [''] * 8)
dv = DataValidation(type='list', formula1='"pass,fail,uncertain"', allow_blank=True); ws.add_data_validation(dv)
dv2 = DataValidation(type='list', formula1='"not applicable,target only,other resources only,both"', allow_blank=True); ws.add_data_validation(dv2)
for col in 'CEFG': dv.add(f'{col}2:{col}{len(key) + 1}')
dv2.add(f'D2:D{len(key) + 1}')
for c in ws[1]: c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='1F3864'); c.alignment = Alignment(wrap_text=True, vertical='top')
for col, wdt in zip('ABCDEFGHIJ', [9, 26, 14, 22, 15, 15, 18, 60, 12, 12]): ws.column_dimensions[col].width = wdt
ws.freeze_panes = 'A2'
gi = wb.create_sheet('Instructions')
txt = ['Second blinded rating of model explanations (Study 1)', '',
 'Open each review page, read the query, the exact model output, and the 18 resource descriptions, then rate four dimensions as pass, fail, or uncertain.',
 'Claim support: pass only if every substantive claim in the explanation, including claims about lower-ranked resources, is supported by the supplied descriptions.',
 'Claim support scope: if claim support is fail, record whether the unsupported claim(s) concern the first-ranked resource only, other resources only, or both; otherwise choose not applicable.',
 'No contradiction: fail if any claim conflicts with the supplied descriptions. A claim that is merely absent from the descriptions is unsupported, not contradicted.',
 'Evidence support: pass if the quoted excerpts support the recommendation.',
 'Query responsiveness: pass if the answer addresses the query.',
 'If the output is not valid JSON, rate the readable content as it stands.',
 'Rate items in the order listed. Do not consult other raters, the study results, AI tools, or the folder key_do_not_open. Do not change ratings after completion.',
 'Give a one-sentence rationale for every fail or uncertain rating.']
for t in txt: gi.append([t])
gi.column_dimensions['A'].width = 140; gi['A1'].font = Font(bold=True, size=13)
for r in gi.iter_rows():
    for c in r: c.alignment = Alignment(wrap_text=True)
wb.move_sheet('Instructions', -1); wb.save(f'{OUT}/second_rater_rating_sheet.xlsx')
print(collections.Counter(k['condition'] for k in key), collections.Counter(k['query_type'] for k in key), len(key))
