# Revision materials (Reviewer 1): additional models and length-matched control

Materials for the revision of "Evaluating Generative Engine Optimization for Educational Resource Selection" (analyses performed in response to Reviewer 1, comments 1–3). The analyses performed in response to Reviewers 2 and 3 are in `../revision_r2/`.

- `protocol_revision_r1.md`: revision protocol (conditions, schedules, analyses, equivalence margin), fixed before the runs.
- `freeze/frozen_manifest.json`: SHA-256 hashes of 105 input files recorded before the first request.
- `corpus/`: the original four conditions and the new `padded_baseline` condition (`plan/padding_log.json` lists per-document word counts).
- `plan/`: system prompt, label mappings, relevance labels, queries, and schedules (`schedule_5cond_810.csv` for Nemotron 3.5 Bolt, MiniMax M3.1 Flash, and Step 5 Preview, with interleaved shard files; `schedule_nemotron_324.csv` for the Nemotron 3 Ultra baseline rerun and padded baseline).
- `scripts/`: padding, schedule generation, runner (`run_revision.py`; Study 1 scoring imported unchanged), analysis (`analyze_revision.py`), the exploratory label-normalization sensitivity analysis (`sensitivity_id_normalization.py`, `sensitivity_contrasts.py`), and the exploratory truncation decomposition for Step 5 Preview (`sensitivity_truncation.py`).
- `runs/`: per-request request bodies, raw API attempts, and scored results for `M1_nemotron` (324), `M2_minimax` (MiniMax M3.1 Flash, 810), `M3_bolt` (Nemotron 3.5 Bolt, 810), and `M4_step` (Step 5 Preview, 810); `runs/aborted/` holds the first, abandoned MiniMax attempt of 2 December and its probe log (not analyzed).
- `analysis/`: `revision_results.json` (all contrasts, Holm adjustment, 90% CIs, LPM) and the sensitivity outputs.
- `DEVIATIONS.md`: all execution deviations, with timestamps.

Reproduce: `python3 scripts/analyze_revision.py` (also reproduces Table 3 of the original study from `plan/per_response_metrics.csv`), then `python3 scripts/sensitivity_id_normalization.py` and `python3 scripts/sensitivity_contrasts.py` (Nemotron 3.5 Bolt), and `python3 scripts/sensitivity_truncation.py M4_step`.
