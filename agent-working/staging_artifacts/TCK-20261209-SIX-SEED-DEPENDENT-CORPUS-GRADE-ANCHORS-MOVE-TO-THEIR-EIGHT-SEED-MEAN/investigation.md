---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261209-SIX-SEED-DEPENDENT-CORPUS-GRADE-ANCHORS-MOVE-TO-THEIR-EIGHT-SEED-MEAN
artifact_type: investigation
tags: [testing, corpus, calibration]
---

# Investigation

## What the code does today (read at 6d9f0e992)
- Each of the 6 tests runs ONE audit_mode trial at the anchor seed (`n_trials = 1`), then asserts the grade within ±1 band (`_snap_failure`) and the score within `_within_score_tolerance(mean, anchor, abs_floor=0.05)`, i.e. max(0.05, 20% of the anchor). `_anchor()` reads `grade_anchors.json`; the tests keep no value of their own.
- `urban_political_seed123_1000t_social_economy_grade_stability` guards SOCIAL **and** ECONOMY. Only SOCIAL becomes grade-only. ECONOMY keeps its score check, and its known entry (owner rpg-planner) was removed when S2a landed (U7, #1045 7551489695 / 7554399831; main cbe8613c4), so nothing of it is left for us to retire.
- `simq_reanchor.py` cannot take a supplied value. `audit_values` needs two isolated runs of one key (rep 1 and 2), identical on every pillar; the kit's rows carry `rep` 1 for every offset and `k` 1..8, so they collide in `load_rows` and would be refused. Its `--only` mode re-anchors a whole run key, but only one pillar of each key may move here.
- Fixture readers found by grep (`grade_anchors`): the ticket lists 9; two more read it: `tests/tools/test_corpus_registry.py` and `tests/integration/test_world_profile_feature_flag_guardrail.py`. `tools/generate_corpus_registry.py` reads it too (one entry per run key; it does not copy scores, to be confirmed by running its `--check` if it has one).
- Commits under src/, data/ or config/ since db574c48b: 3 (#1081 known-places writer, a1b596a52 goal-choice trace, #1085 quest project end). None can be shown by diff to leave the 6 rows alone without running them, so the diff-proof route of AC1 is not taken.

## Tolerance check (≥3 sd, today's tolerance, AC2 means from ac2_v2_out/summary.txt)
| row | mean | sd | tolerance max(0.05, 20%) | 3 sd | ok |
|---|---|---|---|---|---|
| FLW s42 SOCIAL | 74.37 | 4.11 | 14.87 | 12.33 | yes |
| marches s42 NARRATIVE | 3.6925 | 0.157 | 0.738 | 0.471 | yes |
| FLW s123 COMBAT | 0.2696 | 0.015 | 0.0539 | 0.045 | yes (3.6 sd, the tightest) |
| FE s42 NARRATIVE | 1.8775 | 0.091 | 0.3755 | 0.272 | yes |
| urban s42 1000t SOCIAL | 43.10 | 2.02 | 8.62 | 6.06 | yes |
Redone on the re-measured values; a row that fails goes to the owner.

## Cost of the re-measure
The 6 keys took 1277 s of run wall time in the AC2 run (all 11 keys: 1913 s). The ticket's "about 6 min" is wrong: expect about 21 min for 48 cells at `-n 1`.
