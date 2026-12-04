"""Content-adding GEO variant (Agarwal et al.-style: cite sources, statistics addition, quotation addition,
authoritative framing), built deterministically from verifiable MIT Learn catalogue facts (snapshot used in Study 2,
retrieved October 2026). The verbatim baseline document is kept unchanged at the top; the added section follows it.
No fact is invented: every added value comes from the catalogue record of the same course run."""
import json, csv, re, os, html
S2 = "/home/user/workspace/study2"
cat = json.load(open(f"{S2}/source/ocw_catalog_raw.json"))
byid = {c['readable_id']: c for c in cat}; byurl = {c['url'].rstrip('/'): c for c in cat}
urls = {r['doc_id']: r['source_url'].rstrip('/') for r in csv.DictReader(open(f"{S2}/corpus/competitor_metadata.csv"))}
os.makedirs("corpus/content_geo", exist_ok=True); log = []
def first_sentence(t):
    t = re.sub(r"\s+", " ", t).strip(); m = re.match(r"(.+?[.!?])(\s|$)", t); return m.group(1) if m else t
for i in range(1, 49):
    d = f"DOC_{i:03d}"; base = open(f"{S2}/corpus/baseline/{d}_baseline.md", encoding="utf-8-sig").read()
    num = re.match(r"# ([^:]+):", base).group(1).strip(); term = re.search(r"Term: (.+)", base).group(1).strip()
    c = byid.get(num + "+" + term.lower().replace(" ", "_")) or byurl.get(urls.get(d, ""))
    assert c, d
    run = next((r for r in c['runs'] if r['id'] == c.get('best_run_id')), c['runs'][0])
    instr = [x['full_name'] for x in run.get('instructors') or []]
    feats = list(c.get('course_feature') or []); topics = [t['name'] for t in c.get('topics') or []]
    dept = c['departments'][0] if c.get('departments') else None
    school = (dept or {}).get('school') or {}
    desc = re.search(r"Description:\s*\n(.+?)\n\s*\n", base.replace("\r", ""), re.S).group(1).strip()
    lines = ["", "Source and authority:",
             f"This course is published by MIT OpenCourseWare, the open-publication platform of the Massachusetts Institute of Technology"
             + (f", and is offered by the {dept['name']} department" if dept else "") + (f" of the {school['name']}" if school.get('name') else "")
             + f" (source: {c['url']}).",
             (f"Instructors: {', '.join(instr)}." if instr else "Instructors: not listed in the catalogue."), "",
             "Course facts from the MIT Learn catalogue:",
             f"- Recorded page views: {c['views']:,}" if c.get('views') is not None else "- Recorded page views: not listed",
             f"- Types of course materials available: {len(feats)}" + (f" ({'; '.join(feats)})" if feats else ""),
             f"- Subject areas tagged: {len(topics)}" + (f" ({'; '.join(topics)})" if topics else ""),
             f"- Instructors listed: {len(instr)}", "",
             "Quotation from the official course page:",
             f"\u201c{first_sentence(desc)}\u201d (MIT OpenCourseWare, {c['url']})", ""]
    txt = base.rstrip("\r\n").replace("\r\n", "\n") + "\n" + "\n".join(lines)
    open(f"corpus/content_geo/{d}_content_geo.md", "w", encoding="utf-8").write(txt)
    log.append(dict(doc_id=d, catalogue_readable_id=c['readable_id'], url=c['url'], views=c.get('views'), n_features=len(feats),
                    n_topics=len(topics), n_instructors=len(instr), baseline_words=len(base.split()), content_geo_words=len(txt.split())))
w = csv.DictWriter(open("corpus/content_geo_log.csv", "w", newline=""), fieldnames=list(log[0])); w.writeheader(); w.writerows(log)
import statistics as S
print(len(log), "baseline words", S.mean(x['baseline_words'] for x in log), "content words", S.mean(x['content_geo_words'] for x in log))
