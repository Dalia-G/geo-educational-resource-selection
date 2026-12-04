"""Length-matched control: verbatim baseline + neutral, course-independent filler,
padded per document to the word count of that document's full_geo variant."""
import glob, os, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILLER = [
 "This page is part of an openly available archive of course materials.",
 "The page is reproduced as published and is not updated after the term in which the course was offered.",
 "Viewing the page does not require registration or an account.",
 "No academic credit, certificate, or formal recognition is offered through this archive.",
 "Materials may be read online or saved for personal offline use.",
 "Some linked files may require common software for viewing, such as a web browser or a document reader.",
 "The archive does not provide instructor support, grading, or responses to individual questions.",
 "Reuse of the materials is governed by the license terms stated by the publisher.",
 "Users are encouraged to check the publisher's website for the most recent version of any page.",
 "The arrangement of sections on this page follows the publisher's standard page layout.",
 "Navigation links at the top and bottom of the page lead to other parts of the archive.",
 "Accessibility features depend on the browser and assistive technologies used to view the page.",
]
def words(t): return len(t.split())
out = os.path.join(ROOT, "corpus", "padded_baseline"); os.makedirs(out, exist_ok=True)
log = []
for f in sorted(glob.glob(os.path.join(ROOT, "corpus", "baseline", "*.md"))):
    doc = os.path.basename(f)[:7]
    base = open(f, encoding="utf-8-sig").read()
    full = open(glob.glob(os.path.join(ROOT, "corpus", "full_geo", doc + "*.md"))[0], encoding="utf-8-sig").read()
    target = words(full)
    head = "Additional information:"
    added, sents = words(head), []
    for s in FILLER:  # fixed order; stop at the sentence that brings length closest to target
        if abs(words(base) + added + words(s) - target) < abs(words(base) + added - target):
            sents.append(s); added += words(s)
        else:
            break
    text = base.rstrip("\n") + "\n\n" + head + "\n" + " ".join(sents) + "\n"
    open(os.path.join(out, doc + "_padded_baseline.md"), "w", encoding="utf-8", newline="\n").write(text)
    log.append({"doc": doc, "baseline_words": words(base), "full_geo_words": target, "padded_words": words(text)})
json.dump(log, open(os.path.join(ROOT, "plan", "padding_log.json"), "w"), indent=1)
import statistics as st
print("mean baseline", st.mean(r["baseline_words"] for r in log), "full", st.mean(r["full_geo_words"] for r in log),
      "padded", st.mean(r["padded_words"] for r in log), "max|dev|", max(abs(r["padded_words"]-r["full_geo_words"]) for r in log))
