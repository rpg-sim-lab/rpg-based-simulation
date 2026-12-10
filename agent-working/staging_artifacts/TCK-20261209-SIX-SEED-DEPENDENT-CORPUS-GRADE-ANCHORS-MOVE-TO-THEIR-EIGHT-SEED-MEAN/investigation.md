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
- `urban_political_seed123_1000t_social_economy_grade_stability` guards SOCIAL **and** ECONOMY. SOCIAL became grade-only first; the owner then ruled ECONOMY grade-only on this row too (#1045 7575053885, spread sd 0.089 against a 0.05 tolerance). Earlier text: ECONOMY keeps its score check, and its known entry (owner rpg-planner) was removed when S2a landed (U7, #1045 7551489695 / 7554399831; main cbe8613c4), so nothing of it is left for us to retire.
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

## 2026-12-10: FLW s42 SOCIAL, plain reads of existing rows.jsonl (inspected), no new run (rpg-planner AC6 request 12-10)

Values read by testing-planner from the two existing rows.jsonl files (inspected); no run, no new script on my side. The AC2 v2 row set is `/mnt/data2/rpg-measure/single-trial-determinism/ac2_v2_out/rows.jsonl`; half A is `/mnt/data2/rpg-measure/six-seed-anchor-means/remeasure_874be2f86_4469e8a7e/spread/rows.jsonl`.

| set | head | k = 1..8 SOCIAL | mean | sd | grade |
|---|---|---|---|---|---|
| half A | 874be2f86 | 71.95, 71.97, 72.04, 72.04, 71.97, 72.06, 71.99, 72.205 | 72.03 | 0.08 | S x 8 |
| AC2 v2 | db574c48b | 76.495, 76.515, 65.95, 76.495, 76.495, 76.575, 76.495, 69.935 | 74.37 | 4.11 | S x 8 |

- Caveat: db574c48b is not dbc85699c (#1081, #1083 to #1085, 24 src/config/data files), so there is no exact pre-S2a mean to compare against.
- Reading: the jump past the 57.315 anchor first appeared on the escorts head (#1045 7453086617), before S2a. S2a narrowed the sd from 4.11 to 0.08 and lowered the mean by about 2.3.
