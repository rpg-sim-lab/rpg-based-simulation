---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261209-SIX-SEED-DEPENDENT-CORPUS-GRADE-ANCHORS-MOVE-TO-THEIR-EIGHT-SEED-MEAN
artifact_type: plan
tags: [testing, corpus, calibration]
---

# Plan (for testing-planner review; no code yet)

## (a) Scope 1: re-measure on the landing head
- Landing head = origin/main at the time of the S9 (now dbc85699c) plus this branch's tooling commits (the measured tree is a `git archive` of that exact commit, fresh, never a reused tree). Record the sha in the provenance.
- The kit (evidence/single-trial-spread-kit 23ead9a60) has no key filter: `run_all_cells` loops over all 11 keys (88 cells, 32.5 min). Option A (recommended): one small kit commit adding `--keys` (6 keys, 48 cells, about 21 min), with its test, a new sha and a new S9 for the kit tests. Option B: no kit change, run all 88 cells (32.5 min) and use the 6 keys' rows. A costs one kit test run (about 1 min) and saves about 11 min of host time.
- Disk: /mnt/data2 has 7.4G free (93%). The AC2 tree3 was 3.2G; expect about 2.5G for 48 cells. The delete afterwards is an owner ask (not S12, not S11). Check `df` first.
- Needs: S9 (script sha + head), rpg-planner's GO, busy gate. Positive control and negative controls run first as in AC2, so a wrong tree stops the run.

## (b) Writing the means into grade_anchors.json
`simq_reanchor.py` takes no supplied value (see investigation). Plan: a new mode `--spread-rows rows.jsonl --pillar RUN_KEY:PILLAR ...` in `tools/test_architecture/simq_reanchor.py` (module is mine). It
- accepts 8 rows for the key (k = 1..8), each exit 0, `audit_mode` and `signals_zeroed` true, the pillar `ok` in all 8; refuses anything else (nothing written, exit 2);
- writes score = the mean of the 8 `norm` values and grade = the grade of that mean from `config/simulation_quality/grade_thresholds.yaml` (the quality hub's own `_assign_grade`), for the named (key, pillar) only; every other pillar and key is byte-identical;
- writes a provenance table per row: committed anchor, n, mean, sd, min, max, tolerance, 3-sd check, grade of the mean, per-offset grades, head sha, run ids; the table goes into the PR body and the ticket.
Tests: positive, a refused short set, a non-ok pillar, a changed-neighbour check, the 3-sd flag. The grades of the 5 means are read off the thresholds, not copied from the per-run grades (for example FE s42 NARRATIVE: anchor S, all 8 runs A, so the mean's grade is A).

## (c) Grade-only urban s123 1000t SOCIAL
In `test_urban_political_seed123_1000t_social_economy_grade_stability`, SOCIAL keeps `_snap_failure` (±1 band on the anchor grade, S) and loses the score check; ECONOMY became grade-only too after the owner's answer (#1045 7575053885). The docstring gains a paragraph: this check cannot see a SOCIAL shift that stays inside the S band (AC2 range 25 to 44; mean 36.1, sd 6.65). No other test changes shape. The 5 mean tests only get a docstring line that the anchor is the 8-seed mean and the test draws k = 0.

## (d) Fixture readers to run (Scope 4), all at `-n 1`
| file | slow | notes |
|---|---|---|
| tests/unit/worldassembly/test_corpus_diversity.py | many `slow` and `resource_budget_large` | the 6 tests are slow; run the 6 by node id in a host gap, then the file's fast tests |
| tests/simulation_quality/test_grade_regression.py | 1 slow (long-run) | the fast 200t anchor band tests run engine runs (minutes) |
| tests/simulation_quality/test_anchors_audit_mode.py | none | |
| tests/simulation_quality/test_evaluate_harness.py | none | |
| tests/simulation_quality/test_idea4_regression_coverage_confirmation.py | none | |
| tests/unit/worldassembly/test_throttled_kernel_smoke.py | 1 slow | |
| tests/unit/tools/test_simq_pillar_compare.py, test_simq_audit_gaps.py | none | |
| tests/tools/test_evaluate_simq_scenario_scope.py | none | |
| tests/tools/test_corpus_registry.py (added) | none | also `generate_corpus_registry --check` |
| tests/integration/test_world_profile_feature_flag_guardrail.py (added) | none | |
Plus the new reanchor tests and tests/unit/tools. Host runs need S9 and GO each. A reader that pins one of the 5 values is listed in Implementation Notes and changes only with the fixture.

## (e) Retiring the FLW s42 SOCIAL entry
After the re-anchor, run `test_frontier_living_world_seed42_200t_social_grade_stability` (slow, 1 trial, k = 0). Pass: delete the entry (testing-planner's, expires 12-31) and say so in the ticket. Fail: keep it and report the value; no other entry on these rows is touched. Entries on `frontier_extended_seed42` NARRATIVE, `urban_political_seed42_1000t` and `urban_political_seed123_1000t` exist with other owners; their retirement needs the owner's OK, and I ask first.

## (f) S2a ordering
rpg-planner's rule: whichever of this and S2a lands second re-anchors against the other. Plan: measure on the head the planner names at GO time. If S2a merges before this PR, redo (a) on that head (about 21 min) and re-anchor again. If this lands first, S2a's ticket carries the line (lane A adds it). The PR states the measured head.

## Order of work
1. Plan review. 2. Tooling commit (spread mode, tests, one S10 for tooling is not needed: PR carries it). 3. Kit `--keys` commit and S9 (if A). 4. Re-measure (host). 5. Re-anchor, test edits, entry retirement. 6. Readers (host gaps). 7. rpg-planner review of values (AC6), close, S10, PR.

## What landed (written at close, 2026-12-10)
As planned, with three changes: S2a landed first (main cbe8613c4), so the re-measure ran on the merged head 874be2f86 and replaced the AC2 means; the re-measure ran as two host jobs (200t keys, then 1000t keys) with the S12 between them to stay above lane A's 5G disk floor; and the owner ruled urban s123 1000t ECONOMY grade-only too, on that row only (#1045 7575053885). The FLW s42 SOCIAL known-red entry was retired. Results and tables: the ticket's "Result (written at close)" section and the two TSVs here.
