# Run B protocol: competitor-optimized (asymmetric) GEO

Written and frozen before the first Run B request (revision round 2, response to Reviewer 3, comments 1 and 3).

## Question
Does optimizing one non-target resource (the designated competitor), or adding verifiable authority and statistics content to one resource, change which resource the model ranks first?

## Corpus and queries
Study 2 corpus (48 MIT OpenCourseWare resources: 18 targets and 30 same-department competitors) and the 54 Study 2 queries, 3 repetitions each (162 blocks), with the Study 2 label mappings reused unchanged.

## Designated competitor (fixed before Run B, scripts/select_competitor.py)
For each query, the non-target resource that appeared most often in the top three positions across the six Study 2 baseline responses (two models, three repetitions); ties broken by first-place count, then BM25 score, then document ID. Result: 54 queries, 52 with a same-department competitor, 25 distinct competitors.

## Conditions (within each block, order randomized)
1. baseline: all 48 resources in baseline form.
2. competitor_full_geo: designated competitor in the Study 2 full-GEO form; all others baseline.
3. competitor_content_geo: designated competitor in the content-adding form; all others baseline.
4. target_content_geo: target in the content-adding form; all others baseline.

Content-adding form (scripts/build_content_geo.py): verbatim baseline followed by a source-and-authority statement (MIT OpenCourseWare URL, department, school, instructors), course facts (recorded page views, number and names of material types, subject tags, number of instructors), and a quotation of the first description sentence with its URL. All values come from the MIT Learn catalogue record of the same course run used in Study 2; nothing is invented. This operationalizes the cite-sources, statistics-addition, quotation-addition, and authoritative-framing strategies of Aggarwal et al. (2024) without fabricated content.

## Models and settings
M1 nvidia/nemotron-3-ultra-550b-a55b and M2 minimaxai/minimax-m2.7 via the NVIDIA endpoint; Study 2 system prompt, strict JSON schema (response_format json_schema), temperature, token limit, reasoning setting, and retry policy unchanged (study2_config.json). Condition-order seed 20261204; block order shuffled per model with the same seed. 1,296 requests.

## Outcomes
Primary for competitor conditions: competitor ranked first (versus baseline). Secondary: competitor in top three; competitor rank (unranked = 6). Primary for target_content_geo: target ranked first. Inference: block-level differences aggregated to the 18 target clusters, exact sign-flip test, Holm correction across the 6 primary contrasts (3 conditions x 2 models); equivalence margin +/-10 percentage points (cluster bootstrap 90% CI), with a post hoc +/-5 point TOST reported as exploratory.
