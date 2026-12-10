---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261209-SIX-SEED-DEPENDENT-CORPUS-GRADE-ANCHORS-MOVE-TO-THEIR-EIGHT-SEED-MEAN
phase: done
date: 2026-12-09
tags: [testing, corpus, calibration]
---

# TCK-20261209-SIX-SEED-DEPENDENT-CORPUS-GRADE-ANCHORS-MOVE-TO-THEIR-EIGHT-SEED-MEAN

## Title
Six corpus grade anchors whose verdict depends on the seed alone move to their 8-seed mean; urban s123 1000t SOCIAL becomes a grade-only check

## Status
DONE

## Tier
standard

## Type
repair

## Priority
P1

## Request Summary
This is AC5 of TCK-20261206-SINGLE-TRIAL-200T-CORPUS-GRADE-VERDICTS-FLIP-ON-SMALL-TRAJECTORY-CHANGES.
- AC2 measured each guarded corpus pillar over 8 runtime-seed offsets (anchor seed + k, k = 1..8) at db574c48b (S9 #1045 7525155287; /mnt/data2/rpg-measure/single-trial-determinism/ac2_v2_out/summary.txt, sha256 cbd414ce…).
- On 6 rows the single-trial verdict passes or fails depending only on the seed.
- The owner chose "Re-anchor to 8-seed mean (Recommended)" (#1045 7539158794; ask 7539047563). rpg-planner reviewed the values and did not object, and set the conditions below.

Rows (the AC2 mean is a starting point only; the values that land are re-measured, see Scope 1):

| test key | pillar | today's anchor | AC2 8-seed mean (sd) | new shape |
|---|---|---|---|---|
| frontier_living_world_seed42_200t | SOCIAL | S 57.3150 | 74.37 (4.11) | mean, today's tolerance |
| frontier_marches_seed42_200t | NARRATIVE | S 3.1538 | 3.6925 (0.157) | mean, today's tolerance |
| frontier_living_world_seed123_200t | COMBAT | B 0.3333 (S2a re-anchor; was B 0.2308) | 0.2696 (0.015) | mean, today's tolerance |
| frontier_extended_seed42_200t | NARRATIVE | S 2.2778 | 1.8775 (0.091) | mean, today's tolerance |
| urban_political_seed42_1000t | SOCIAL | S 51.887 | 43.10 (2.02) | mean, today's tolerance |
| urban_political_seed123_1000t | SOCIAL | S 30.953 (S2a re-anchor; was S 53.80) | 36.10 (6.65) | grade-only (S band), no score check |

## Scope
1. **Re-measure on the landing head** (condition 1, rpg-planner). Run the 8 seed offsets for the 6 keys on the main head this change lands on, using the AC2 kit (evidence/single-trial-spread-kit, 23ead9a60), under its own S9 and rpg's host GO. About 6 min of host time. The other way to meet the condition is to show, by the diff, that no commit since db574c48b reaches these rows; "reaches" means any change under src/, data/ or config/ that the runs read. If either way is skipped, a shifted mean becomes the new anchor without anyone seeing it.
2. **Re-anchor** the 5 mean rows in `tests/simulation_quality/fixtures/grade_anchors.json` to the re-measured 8-seed mean, with the grade read off the mean. Use the repo's re-anchor tool (`tools/test_architecture/simq_reanchor.py`) if it can take a supplied value, and never hand-edit numbers without recording where they came from. Today's tolerance (max(0.05, 20%), ±1 grade) is unchanged. Record per row that the tolerance still covers ≥3 sd of the re-measured spread. A row where it does not goes back to the owner, not to a wider tolerance.
3. **Grade-only row.** In `test_corpus_diversity.py`, urban_political_seed123_1000t SOCIAL and ECONOMY assert the grade band only (owner #1045 7575053885: that row only, not a blanket ECONOMY rule). The test's docstring and the ticket name what this cannot see (condition 3): a score shift that stays inside the S band, for example 25 to 44, the AC2 range. No other row changes shape.
4. **Every reader of the fixture.** `grade_anchors.json` is also read by tests/simulation_quality (test_grade_regression, test_anchors_audit_mode, test_evaluate_harness, test_idea4_regression_coverage_confirmation), tests/unit/worldassembly/test_throttled_kernel_smoke.py, tests/unit/tools (test_simq_pillar_compare, test_simq_audit_gaps) and tests/tools/test_evaluate_simq_scenario_scope.py. All of them run before the S10, and the slow ones in a host gap. A reader that pins one of these 5 values is listed in Implementation Notes and changes only with the fixture.
5. **Known-red entries** (`tools/test_architecture/slow_known_reds.yaml`): the FLW s42 SOCIAL entry (testing-planner's, expiring 12-31) is retired in this change if that test passes after the re-anchor. Any other entry on these rows is retired only with its owner's OK, recorded here.
6. **S2a ordering** (condition 2, rpg-planner, written verbatim): "Whichever of AC5 and S2a lands second re-anchors against the other." Lane A's S2a (TCK-20261207-SUBJECTS-CHOOSE-FOOD-FROM-THEIR-KNOWN-PLACES) changes forage and hunger and will likely move FLW/urban SOCIAL and FE NARRATIVE. If S2a lands first, Scope 1 runs on that head. If this lands first, S2a's ticket carries the matching line (lane A is adding it, citing 7539158794).

## Out of Scope
- The 3 moved-value rows: FE s123 PROGRESSION (TCK-20261204-RESUME-THE-LEVELLING-PACE-AFTER-THE-FIGHT-SUPPLY-WORK), and GF3_42 s123 NARRATIVE and selfmodel_probe WORLD (TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT).
- The 2 stable rows: urban s123 500t COGNITION and urban s42 200t SOCIAL.
- Any tolerance change, multi-seed trial count or new guard shape beyond the owner's answer.
- Any src change.

## Acceptance Criteria
- [x] AC1: the 8-seed means are re-measured on the landing head under an S9 (ids recorded), or a diff proof shows that no commit since db574c48b reaches the 6 rows.
- [x] AC2: the 5 mean rows carry the re-measured mean in grade_anchors.json, with the per-row ≥3 sd check recorded. Any row that fails the check is sent back to the owner and not landed.
- [x] AC3: urban s123 1000t SOCIAL and ECONOMY assert the grade band only (owner #1045 7575053885, that row only), and the docstring names both blind spots.
- [x] AC4: every fixture reader listed in Scope 4, plus test_corpus_diversity.py, passes at `-n 1` on the landing head (the slow ones in a host gap), with outputs read. (Met 2026-12-10 at fe4d7b947: file readers 313 passed + `generate_corpus_registry --check` rc 0; simulation_quality readers 55 passed, 82 skipped; the 6 corpus tests slow, 6 passed; S9 #1045 7577378784, result #1045 7577482107.)
- [x] AC5: the FLW s42 SOCIAL known-red entry is retired, or this ticket says why not. Other entries change only with their owners' OK.
- [x] AC6: rpg-planner has reviewed the landed values before the S10. (Met 2026-12-10: review OK, no blockers, #1045 7577506486; packet #1045 7577488028.)

## Related Tickets
- TCK-20261206-SINGLE-TRIAL-200T-CORPUS-GRADE-VERDICTS-FLIP-ON-SMALL-TRAJECTORY-CHANGES (parent; AC2 table and AC3 answer)
- TCK-20261207-SUBJECTS-CHOOSE-FOOD-FROM-THEIR-KNOWN-PLACES (S2a; ordering line)
- TCK-20261011-SIMQ-GRADE-ANCHORS-RUN-UNDER-AUDIT-MODE
- TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT
- TCK-20261204-RESUME-THE-LEVELLING-PACE-AFTER-THE-FIGHT-SUPPLY-WORK
- TCK-20261208-THE-STATE-FINGERPRINT-DOES-NOT-SEE-SOCIAL-MEMORY-OR-BIOLOGY (the positive-control finding)

## Related Docs
- `docs/testing/regression_policy.md` §11b
- `docs/plans/test_architecture/reference/baseline_change_policy.md` (rule 7: a tolerance comes from measured spread)

## Related Stored Artifacts
- /mnt/data2/rpg-measure/single-trial-determinism/ac2_v2_out/ (rows, summary, controls; outside the repo)

## Related Code Areas
- `tests/simulation_quality/fixtures/grade_anchors.json`
- `tests/unit/worldassembly/test_corpus_diversity.py`
- `tools/test_architecture/simq_reanchor.py`
- `tools/test_architecture/slow_known_reds.yaml`

## Assumptions / Open Questions
- The test still runs one trial at the anchor seed (k = 0), which is not one of the 8 offsets. The new anchor is the 8-seed mean, so the k = 0 value is one draw from that spread. The test itself checks it on the landing head (AC4).
- simq_reanchor.py may only re-anchor from a single run. If so, the plan states how a supplied mean is recorded instead.

## Durable state, lifecycle and clocks
The FLW s42 known-red entry expires on 2026-12-31. This ticket retires it, or the parent's AC5 asks for a re-date.

## Problem
Six corpus grade checks pass or fail depending only on the runtime seed, so their reds and greens carry little signal. The checks read one anchor from tests/simulation_quality/fixtures/grade_anchors.json (for example tests/unit/worldassembly/test_corpus_diversity.py:1616, FLW s42 SOCIAL) and compare one run to it.

## Approach
Re-measure the 8-seed mean on the landing head, move the 5 anchors to it under today's tolerance, make the widest row grade-only with its blind spot named, run every fixture reader, and retire the FLW s42 entry.

## Revert Path
Revert the fixture values, the one test change and the entry retirement. The rows go back to single-trial anchors and known-red entries.

## Implementation Notes
Plan review OK (testing-planner, 12-09). Findings that change the Scope text as filed (the Scope stays as filed):
- **Re-measure cost:** about 21 min of host time (48 cells; 1277 s of run time for these 6 keys in the AC2 run), not about 6 min. Disk: /mnt/data2 had 7.4G free; lane A's sweep needs 5G, so the re-measure runs only if df after it stays at or above 5G, and the run's data/runs ids are cleaned by id (S12) right after the rows are written. The archive tree stays until the owner's delete ask.
- **Kit option A:** `--keys` on evidence/single-trial-spread-kit (db79bdf67): the controls and runs limited to named keys; the positive control always runs on FLW s42.
- **Re-anchor tool:** `simq_reanchor.py` cannot take a supplied value (it needs two identical reps of one key). A new spread mode sets named (key, pillar) anchors to the 8-offset mean, with the grade read off the mean under the hub's thresholds, every other pillar byte-identical, and a provenance table. Rows whose grade changes (for example FE s42 NARRATIVE S to A) are listed for rpg-planner's AC6 review.
- **Two more fixture readers than Scope 4 lists:** tests/tools/test_corpus_registry.py and tests/integration/test_world_profile_feature_flag_guardrail.py (both fast). Slow: the 6 corpus tests, test_grade_regression (1 slow plus engine-running fast tests), test_throttled_kernel_smoke (1 slow).
- **Urban s123 1000t** guards SOCIAL and ECONOMY: both are grade-only (owner #1045 7575053885, that row only); the score loop skips exactly those two pillars of that one test. Its known entry (rpg-planner's) was removed by S2a's landing (U7, #1045 7551489695 / 7554399831), so a red there is now triaged to a ticket.
- Re-measure timing: held until S2a is on main (planner decision), so it is not repeated.
- S2a landed first (main cbe8613c4, #1087), merged into this branch: S2a re-anchored two of our rows (FLW s123 COMBAT 0.2308 to 0.3333; urban s123 1000t SOCIAL 53.8 to 30.953; the other four untouched), and removed the known entries for urban s123 social_economy, urban s42 200t social and FLW s123 combat_narrative. The re-measure therefore runs on the merged head, and the AC2 8-seed means in the table above (measured before S2a) are replaced by it; the FLW s42 SOCIAL entry is still present. Per the S2a ordering line this change re-anchors against S2a.

## Result (written at close)

Re-measure on six-seed head 874be2f86 (main cbe8613c4 merged; kit 4469e8a7e; S9 #1045 7573639591; half A and half B host runs, 48 cells all exit 0, positive control OK; S12 records 7574080095 and the half B list filed at 7574944621). Re-anchor run under S9 #1045 7575053885 (script run_reanchor.sh sha256 dad5e880262ffd1aa068b180e38fbad7da471e9bb00f1e92181a08b196ac2d9f). Provenance TSVs, copied beside this ticket's staging artifacts: `table_five_mean_rows.tsv`, `table_urban_s123_view.tsv` (source: `/mnt/data2/rpg-measure/six-seed-anchor-means/remeasure_874be2f86_4469e8a7e/`, run ids in the `run_ids` column).

Five mean rows (now in grade_anchors.json; 0 grade changes; every tolerance covers 3 sd):

| key | pillar | old anchor | n | mean | sd | min | max | tolerance | tol in sd | covers 3 sd | grade of mean | grade changed | per-offset grades |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| frontier_living_world_seed42_200t | SOCIAL | S 57.31 | 8 | 72.028 | 0.08185 | 71.95 | 72.2 | 14.41 | 176 | True | S | False | SSSSSSSS |
| frontier_marches_seed42_200t | NARRATIVE | S 3.154 | 8 | 3.5149 | 0.1015 | 3.434 | 3.677 | 0.703 | 6.925 | True | S | False | SSSSSSSS |
| frontier_living_world_seed123_200t | COMBAT | B 0.3333 | 8 | 0.34733 | 0.008087 | 0.328 | 0.3554 | 0.06947 | 8.59 | True | B | False | BBBBBBBB |
| frontier_extended_seed42_200t | NARRATIVE | S 2.278 | 8 | 2.3668 | 0 | 2.367 | 2.367 | 0.4734 | inf | True | S | False | SSSSSSSS |
| urban_political_seed42_1000t | SOCIAL | S 51.89 | 8 | 48.992 | 1.678 | 48.19 | 53.05 | 9.798 | 5.839 | True | S | False | SSSSSSSS |

Urban s123 1000t (grade-only, owner #1045 7575053885; scores NOT asserted; the fixture keeps its S2a anchors `["urban_political_seed123_1000t"]["SOCIAL"]` S 30.953 and `["urban_political_seed123_1000t"]["ECONOMY"]` B 0.2086258776328987; view only, not applied):

| key | pillar | old anchor | n | mean | sd | min | max | tolerance | tol in sd | covers 3 sd | grade of mean | grade changed | per-offset grades |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| urban_political_seed123_1000t | SOCIAL | S 30.95 | 8 | 32.374 | 4.162 | 26.84 | 40.45 | 6.475 | 1.556 | False | S | False | SSSSSSSS |
| urban_political_seed123_1000t | ECONOMY | B 0.2086 | 8 | 0.21663 | 0.08934 | 0.1147 | 0.3458 | 0.05 | 0.5596 | False | B | False | BBBBBBBB |

The eight ECONOMY values (per offset k = 1..8): 0.346, 0.115, 0.182, 0.199, 0.346, 0.117, 0.196, 0.233 (B x 8).

AC6 note on FE s42 NARRATIVE (sd 0.0, 8 identical values): checked by testing-planner at half A (plain JSON read, inspected): the seed reaches the trajectory (8 distinct end_state hashes, 8 distinct fingerprints, SOCIAL takes 6 values), so NARRATIVE on this row is seed-insensitive after S2a (#1045 7574073481).

FLW s42 SOCIAL known-red entry (testing-planner's, expiring 12-31): retired in this change, whole entry, no tombstone; its post-change pass is checked at AC4. Other entries unchanged.

## Test Summary
- Tooling tests (S9 #1045 7540385898 + amends 7540395447, 7541791165, 7573639591 for the kit rerun): simq_reanchor/pillar_compare/audit_gaps 87 passed; tests/unit/tools (not slow) 1536 passed; kit tests 38 passed (kit 4469e8a7e, after fixing one test of mine that seeded a row without run_id).
- Re-measure at six-seed head 874be2f86 (S9 #1045 7573639591): half A (4 200t keys + positive control) and half B (2 1000t keys), 48 cells, all exit 0, positive control OK; plus tools pytest 158 passed and corpus non-slow 65 passed.
- Re-anchor run (S9 #1045 7575053885): 0 grade changes on the 5 mean rows, every tolerance covers 3 sd.
- AC4 readers at fe4d7b947 (S9 #1045 7577378784): 313 passed; 55 passed and 82 skipped (skip reasons not read, no `-rs`); 6 corpus tests 6 passed in 171 s. The first AC4 attempt (script f4efda5a) ran nothing: an unbound `$3` in my script, voided, kept as run_readers.v1.sh.
- Outputs: /mnt/data2/rpg-measure/six-seed-anchor-means/ (outside the repo); provenance TSVs are in this ticket's staging dir.

## Files Changed
- tests/simulation_quality/fixtures/grade_anchors.json (5 scores to their 8-offset means)
- tests/unit/worldassembly/test_corpus_diversity.py (URBAN_POLITICAL_SEED123_1000T_GRADE_ONLY_PILLARS = {SOCIAL, ECONOMY}, blind-spot docstring, anchor notes on the 5 mean tests)
- tools/test_architecture/simq_reanchor.py, tests/unit/tools/test_simq_reanchor.py (spread mode and tests)
- tools/test_architecture/slow_known_reds.yaml (FLW s42 SOCIAL entry retired)
- this ticket, its staging artifacts (stored on close), docs/REGISTRY.yaml, monitoring shards
- evidence branch evidence/single-trial-spread-kit at 4469e8a7e (`--keys`, kit tests; not in this PR)

## Completion Summary
The five corpus grade anchors whose verdict depended on the runtime seed alone now hold their 8-offset mean on main cbe8613c4 (S2a merged first): FLW s42 SOCIAL 72.03, marches s42 NARRATIVE 3.515, FLW s123 COMBAT 0.3473, FE s42 NARRATIVE 2.367, UP s42 1000t SOCIAL 48.99. No grade moved and every tolerance covers 3 sd. UP s123 1000t SOCIAL and ECONOMY became grade-only on that row only (owner #1045 7575053885), with the test's docstring naming what that cannot see. The FLW s42 SOCIAL known-red entry is retired and its test passes (6/6 corpus tests, AC4). Known limits: FE s42 NARRATIVE is seed-insensitive after S2a (sd 0, 8 distinct trajectories, #1045 7574073481); 82 simulation_quality tests were skipped in the reader run and their reasons were not read.
