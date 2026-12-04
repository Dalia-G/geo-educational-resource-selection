# Revision R1 protocol (written and hashed before the first request)

Purpose: respond to the Information reviewer (round 1) on (i) model generality and (ii) the length confound.
Study 1 inputs are reused unchanged: system prompt, 54 queries, 972 relevance labels, 162 label mappings,
648-request schedule order, decoding (temperature 1.0, top-p 0.95, max 2048 tokens, stream off,
chat_template_kwargs.enable_thinking = false), prompt-only JSON (no schema enforcement), 5 s spacing,
3 identical transport retries (15/30/60 s), no content repair. Scoring uses the Study 1 function `assess`
imported unchanged from run_api_main.py; primary endpoint = strict first-selection success.

## Models
- M1 nvidia/nemotron-3-ultra-550b-a55b (Study 1 model; original 648 responses reused).
- M2 minimaxai/minimax-m3.1-flash (different family; selected by the fixed rule logged in model2_selection_log.json).
- M3 nvidia/nemotron-3.5-bolt-e4b (smaller open model, ~4B effective parameters). Amendment made before any M3 study request: the originally planned openai/gpt-oss-20b reached end of life on 2026-11-18 and the Gemma 3 4B/12B endpoints were not deployed; selection log in plan/model3_selection_log.json.
If a model rejects a request parameter in the 1-call technical test, only that parameter is removed for that model, and this is reported.

## Added condition
padded_baseline: verbatim baseline + heading "Additional information:" + course-independent filler sentences
(fixed order, identical across documents), padded per document to the word count of that document's full_geo
variant (mean 162.9 vs 163.1 words; max deviation 8 words). Filler contains no course, topic, or query content.

## Schedules (seed 20261202)
- M2, M3: original 648 order; each block's padded_baseline request inserted at a seeded random position within the block (810 each).
- M1: concurrent baseline re-run + padded_baseline per block, seeded order (324).

## Analyses (unchanged Study 1 method: average repetitions within query; resource-block exact sign-flip test; 20,000-replicate paired block bootstrap, seed 20261020)
1. Generality (M2, M3 separately): entity, FAQ, full vs baseline; Holm across 3 within model. Equivalence: 90% bootstrap CI within +/-10 pp.
2. Length (M1, M2, M3): (a) padded_baseline vs baseline = effect of length alone; (b) full_geo vs padded_baseline = effect of structure at matched length. Holm across these 2 within model. For M1, (a) uses the concurrent baseline re-run; (b) uses the October full_geo responses (non-concurrent; flagged).
3. M1 temporal stability: concurrent baseline re-run vs October baseline (descriptive).
4. Decomposition for every model and condition: valid-output rate and target-first rate among valid outputs.
5. Length-adjusted model (all requests of each model): linear probability model of strict success on condition indicators plus added words per 10 relative to baseline, with query fixed effects and resource-clustered SEs; identified because padded_baseline breaks length-structure collinearity. Secondary to 2.
