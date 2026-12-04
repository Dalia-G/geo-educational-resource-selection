# Revision materials (Reviewers 2 and 3): schema enforcement, lexical baselines, competitor-optimized GEO, and audit reliability

Materials of the revision analyses performed in response to Reviewers 2 and 3 for "Evaluating Generative Engine Optimization for Educational Resource Selection: Controlled Experiments with Large Language Models". The analyses performed in response to Reviewer 1 are in `../revision_r1/`, and the Study 2 materials are in `../study-2/`. The Zenodo DOIs of the original release (v1) and of Study 2 (v2) are unchanged.

## Contents

- `protocol_revision_r2_schema.md`: protocol of Run A (schema-enforced replication of the 648-request Study 1 schedule with Nemotron 3 Ultra).
- `runs/M1_schema/`: request bodies, raw API attempts, and scored results of Run A (648 requests, 4 December 2026).
- `competitor_geo/`: Run B (competitor-optimized and content-adding GEO within the Study 2 design).
  - `protocol_run_b.md`: protocol; `freeze/frozen_manifest.json`: SHA-256 hashes of 157 input files recorded before the first request (16:12:49 UTC, 4 December 2026).
  - `plan/designated_competitors.csv`: the designated competitor of each query and the selection rule; `plan/schedule_competitor_1296.csv`: schedule (seed 20261204).
  - `corpus/content_geo/`: content-adding variants, built from MIT Learn catalogue fields by `scripts/build_content_geo.py` (`corpus/content_geo_log.csv` lists the fields used and word counts).
  - `runs/M1/`: Nemotron 3 Ultra results (648 requests); `runs/aborted/`: the partial MiniMax M3.1 Flash run stopped because of HTTP 502 errors (not analyzed).
  - `analysis/run_b_results_M1.json`: contrasts, Holm adjustment, 90% intervals, equivalence, and secondary outcomes.
- `analysis_r2/`: offline Study 1 analyses (BM25 and TF-IDF baselines, query–target overlap, liberal parsing, Cochran's Q, malformed-output mechanism, BCa and test-inversion intervals, TOST, minimum detectable effects, mixed model, secondary answer metrics), Study 2 lexical baselines, Run A results, evaluator and second-rater agreement (`agreement_r2.json`), Figure 3 (`fig/`), and Table S6 (`Table_S6_query_set.xlsx`).
- `llm_judge/`: LLM evaluator (Step 5 Preview, temperature 0, strict schema): `judge.py`, `drive.sh`, per-output judgments (`runs/`), logs, restart log, and an aborted first attempt with another model (`aborted/`, not analyzed).
- `second_rater/`: blinded package given to the second rater (a co-author who took no part in the first audit): 162 review pages (`review_pages/SR001.html` to `SR162.html`) and the blank rating sheet (`second_rater_rating_sheet.xlsx`); the completed ratings (`returned/second_rater_rating_sheet_completed.xlsx`, 4 December 2026); and the key that links SR identifiers to request identifiers and conditions (`key_do_not_open/second_rater_key.csv`), which was withheld from the rater until the ratings were returned.
- `scripts/`: `r2_offline_study1.py`, `r2_bm25_study2.py`, `analyze_run_a.py`, `fig3_malformed.py`, `make_second_rater_package.py`, `agreement_r2.py`, and the runner and driver scripts used for Run A.
- `DEVIATIONS.md`: all execution deviations of both revisions, with timestamps (items 14–21 concern this revision).

## Reproduce

```
python3 scripts/r2_offline_study1.py        # analysis_r2/study1_offline_r2.json and related CSV files
python3 scripts/r2_bm25_study2.py           # analysis_r2/study2_lexical_baselines.json
python3 scripts/analyze_run_a.py            # analysis_r2/run_a_schema_results.json
python3 competitor_geo/scripts/analyze_run_b.py M1
python3 scripts/fig3_malformed.py
python3 scripts/agreement_r2.py             # LLM evaluator and second-rater agreement
```

The scripts expect the original release (per-response metrics, audit records, and corpus) at the paths set at the top of each script; adjust them to your local copy.
