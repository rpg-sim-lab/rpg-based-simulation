---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261206-SINGLE-TRIAL-200T-CORPUS-GRADE-VERDICTS-FLIP-ON-SMALL-TRAJECTORY-CHANGES
phase: done
date: 2026-12-06
tags: [testing, corpus, calibration, determinism]
---

# TCK-20261206-SINGLE-TRIAL-200T-CORPUS-GRADE-VERDICTS-FLIP-ON-SMALL-TRAJECTORY-CHANGES

## Title
Single-trial 200t corpus grade verdicts flip on small trajectory changes: measure the spread and propose a trial count, tolerance or anchor shape per row

## Status
DONE

## Tier
standard

## Type
repair

## Priority
P1

## Request Summary
The escorts gate re-run (rpg-planner-ubuntu, #1045 7453086617; second addendum 7453104380) moved 4 caravan bodies per cell at t0 and nothing else. It flipped 7 of 11 single-trial grade verdicts on the 7 caravan worlds: 5 failures became passes and 1 pass became a failure. Pillars swung widely, for example generated_frontier_3_42 s123 INFORMATION from 0.58 to 3.89. A pass or a fail on these rows therefore says little about whether the row is right, and an anchor taken from one run pins one trajectory.

Since TCK-20261011-SIMQ-GRADE-ANCHORS-RUN-UNDER-AUDIT-MODE, the stability tests run one trial under `audit_mode`, and two isolated same-sha runs per key were identical (81 of 81; `docs/testing/regression_policy.md` §11b). So the problem is sensitivity to legitimate small changes, not run-to-run noise. Per baseline_change_policy rule 7, a tolerance widened to absorb noise is a measurement problem, so the shape of the guard has to come from measured spread, not a guess.

Ruling for the escorts rows: rpg-planner, #1045 7453327418. testing-planner shaped the proposal with rpg-planner on 2026-12-06.

## Scope
1. **Determinism check first** (rpg-planner's ask, 7453327418). The `test_frontier_living_world_seed42_200t_social_grade_stability` docstring records same-seed trials that differ (16.98/21.31/17.56, then 24.985/20.515/32.53). Establish whether those differences come from the pre-audit-mode throttle (by design, now gone), from per-trial seeds or worker order, or from a determinism leak.
   - Run 2 isolated same-sha processes of that key under `audit_mode` and compare every pillar.
   - Identical: record that the docstring describes pre-§11b behaviour. Its wording is a follow-up for the test file's owner.
   - Different: stop. Report the diff to rpg-planner as an RPG determinism defect, not a tolerance question.
2. **Perturbation spread.** For each of the 11 grade tests on the 7 caravan worlds, on main, measure every pillar under K small perturbations that keep the world's design. Candidates are neighbouring seeds and a one-tick start offset; the plan picks the perturbation and K and states the host cost.
   - Runs go only in a host slot given by rpg-planner or ubuntu, RPG first, under an S9.
3. **Per-row proposal**, from the measured spread. For each row, choose one:
   - one trial as now;
   - a K-seed mean anchor;
   - a tolerance derived from the spread;
   - a grade band.
   State the CI time each option costs. This is an owner ask through lead-planner-u24, with the numbers. No test, anchor or tolerance changes before the owner says yes.
4. **Own the FLW s42 SOCIAL known red** while this ticket is open: `tests.unit.worldassembly.test_corpus_diversity::test_frontier_living_world_seed42_200t_social_grade_stability`, `kind: broken`, owner testing-planner, expiring 2026-12-31. The entry rides the escorts PR as a hunk testing-planner reviews (owner ask (a)).

## Out of Scope
- Re-anchoring any row. rpg-planner and the owner rule on moved values.
- Moving the other 3 rows that fail after the fix away from their owner-approved owners:
  - GF3_42 s123 and urban selfmodel_probe s42 stay under TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT;
  - FE s123 stays under TCK-20261204-RESUME-THE-LEVELLING-PACE-AFTER-THE-FIGHT-SUPPLY-WORK, since its PROGRESSION move is a real levelling change (rpg-planner 7453327418).
- Retiring any entry on a single-trial pass (owner ask (b)). The 5 rows that pass after the fix keep their entries until their own tickets close or 2026-12-31.
- Fixing an RPG determinism leak. If one is found it goes to rpg-planner.

## Acceptance Criteria
- [x] AC1: the determinism check result is recorded, with run ids and a pillar-by-pillar diff. If a leak is found, it is reported to rpg-planner with a ticket id. (Met 2026-12-07: MATCH, no leak; see Implementation Notes.)
- [x] AC2: a spread table for the 11 rows: every pillar, K perturbations, min/max/mean against the anchor and the current tolerance, under a sealed run with S9 ids. (Met 2026-12-09: K=8 seed offsets, S9 7525155287; see Implementation Notes.)
- [x] AC3: the per-row proposal and its CI cost, sent to the owner through lead-planner-u24; the answer's comment id is recorded here. (Met 2026-12-09: ask #1045 7539047563, owner answer 7539158794, "Re-anchor to 8-seed mean (Recommended)".)
- [x] AC4: the FLW s42 entry is on main under this ticket (escorts PR), or this ticket records why it is not. (Met: #1076 merged bc84b796b; owner #1045 7457466703.)
- [x] AC5: before 2026-12-31, either the owner-approved test changes are dispatched as their own ticket, or the entry's re-date is asked for. (Filed 2026-12-09: TCK-20261209-SIX-SEED-DEPENDENT-CORPUS-GRADE-ANCHORS-MOVE-TO-THEIR-EIGHT-SEED-MEAN; met: dispatched 2026-12-09 and closed 2026-12-10 with the FLW s42 SOCIAL known-red entry retired, see below.)

## Related Tickets
- TCK-20261204-CARAVAN-ESCORTS-ARE-DRAWN-ONTO-GOBLIN-CAMP-AND-MINE-TILES-INSIDE-THE-ROAD (the escorts fix whose re-run showed this)
- TCK-20261011-SIMQ-GRADE-ANCHORS-RUN-UNDER-AUDIT-MODE (single trial, audit-mode anchors)
- TCK-20261030-SIMQ-ANCHOR-REDS-SINCE-V1-REANCHOR-NEED-A-BISECT
- TCK-20261204-RESUME-THE-LEVELLING-PACE-AFTER-THE-FIGHT-SUPPLY-WORK
- TCK-20261204-RE-MEASURE-THE-CORPUS-SCORES-THE-CARAVAN-ROAD-FIX-MOVED
- TCK-20261205-THE-FOUR-CORPUS-REDS-FILED-AS-FLAKY-ARE-RE-OWNED-AS-BROKEN
- TCK-20261117-A-DANGER-CONCERN-IS-NEVER-REMOVED-ONCE-ITS-HOSTILE-NO-LONGER-MATTERS (urban s123 500t COGNITION: passes after the fix, entry kept)

## Related Docs
- `docs/testing/regression_policy.md` §11b
- `docs/plans/test_architecture/reference/baseline_change_policy.md` (rule 7)
- `docs/simulation_quality/eval_matrix_results.md` (the earlier trial-to-trial conversions)

## Related Stored Artifacts
- `agent-working/stored_artifacts/TCK-20261011-SIMQ-GRADE-ANCHORS-RUN-UNDER-AUDIT-MODE/`
- `agent-working/stored_artifacts/TCK-20261206-SINGLE-TRIAL-200T-CORPUS-GRADE-VERDICTS-FLIP-ON-SMALL-TRAJECTORY-CHANGES/` (written at close)

## Related Code Areas
- `tests/unit/worldassembly/test_corpus_diversity.py`
- `tools/test_architecture/slow_known_reds.yaml`
- `tools/test_architecture/simq_reanchor.py`

## Assumptions / Open Questions
- Evidence comes from ubuntu's sealed re-run (seal caafc350…, rerun.md e9b58691…), as relayed by the ubuntu lead. testing-planner has not re-read the raw files.
- K, the perturbation and the host belong to the plan. The cost goes in the S9 ask.

## Durable state, lifecycle and clocks
The FLW s42 entry expires on 2026-12-31. AC5 forces a decision before then.

## Problem
A single 200-tick run per row flips its verdict whenever any small change moves the trajectory. So reds and greens on these rows carry little signal, and anchors pin one trajectory. (For example tests/unit/worldassembly/test_corpus_diversity.py:1616, the FLW s42 SOCIAL guard.)

## Approach
Rule out a determinism leak, measure the spread under small perturbations, then let the owner pick each row's guard shape from the numbers.

## Revert Path
Doc and ticket only until AC3. A later test change is reverted on its own.

## Implementation Notes
**AC1, determinism check (2026-12-07): MATCH, no leak.**
- Approvals: S9 #1045 7468972101, amended 7468983742 (one busy_gate, `busy_gate.sh` b1b1bafc, before the single invocation). rpg-planner HOST GO 08:33. Owner delete scope 7468968297, exact ids, scratch tree only.
- Tree: `git archive` of main db574c48b at /mnt/data2/rpg-measure/single-trial-determinism/tree-db574c48b.
  - Manifest tree_manifest.sha256, sha256 9a101391f7a2…, 21385 files, equal to the blob count.
  - Re-hash after the run: all 21385 files are byte-identical. The only additions are 514 `__pycache__/*.pyc` files written by the calibrate child processes. They are kept; there is no delete ask.
- Command: `python -m tools.test_architecture.simq_audit_rows --fixture tests/simulation_quality/fixtures/grade_anchors.json --out .../out --workers 1 --key frontier_living_world_seed42_200t`. Each rep is its own `calibrate_simq --audit-mode` process.
- Executed by testing-implementer. testing-planner read rows.jsonl.
- Runs: rep 1 `frontier_living_world_42_200_2526273_ba68e48d` (16.1 s), rep 2 `frontier_living_world_42_200_2526997_f89a21ff` (14.9 s). Both rc 0, with audit_mode and signals_zeroed True on both. The run ids were filed on #1045 (7469012678) and the folders deleted by the tool.
- Every cell is identical between the two reps:

| pillar | grade | norm | raw | events |
|---|---|---|---|---|
| SOCIAL | S | 76.48 | 15296 | 4093 |
| COMBAT | B | 0.32990 | 64 | 35 |
| ECONOMY | A | 0.60914 | 120 | 20 |
| PROGRESSION | S | 2.13131 | 422 | 30 |
| INFORMATION | A | 1.64706 | 280 | 31 |
| WORLD | B | 0.44 | 88 | 20 |
| NARRATIVE | S | 2.47959 | 486 | 82 |
| COGNITION | no-data | | 3 | 2 (min 3) |
| AGENCY, FACTION | no-data | | 0 | 0 |

  Overall: S 12.016713964947328.
- Reading:
  - The docstring's same-seed spread (16.98/21.31/17.56, 24.985/20.515/32.53) was measured on the throttled kernel without audit_mode, as the docstring itself says. That is pre-§11b behaviour, not a leak.
  - The wording fix belongs to rpg-planner, who holds it until the AC2 plan: it goes in with any test change, or as a small ticket on rpg-planner's side.
  - SOCIAL 76.48 on main equals the escorts-head value, so the FLW s42 red is deterministic and owned by #1076's entry.
  - At about 15 s per 200t rep, AC2's perturbation spread is cheap.

**AC2, perturbation spread (2026-12-09): measured; the table is below.**
- Approvals: the kit evidence/single-trial-spread-kit at 23ead9a60 (S10 #1045 7525155287, kit tests 34 passed under S9 7522003758). Run S9 7525155287 (amended from 7506946000 p3). Recompute S9 7526764890. rpg-planner HOST GOs. Owner delete of the scratch trees 7526773988, logged 7526867306.
- Tree: a fresh `git archive` of main db574c48b (tree3). Its re-hash after the run showed 0 changed and 0 removed against the manifest; the only additions were the 89 data/runs dirs.
- Perturbation: runtime seed = anchor seed + k, for k = 1..8. The world and the compile are unchanged. Each run is one `calibrate_simq --audit-mode` child. 88 runs + 1 repeat, all exit 0, 00:49 to 01:21 (32.5 min).
- Positive control (frontier_living_world_seed42_200t): the k1 repeat was identical on the engine fingerprint, the pillar vector and the canon dump. k1 and k2 differed on the pillar vector and the dump. The engine fingerprint was the same for k1 and k2, which is evidence for TCK-20261208-THE-STATE-FINGERPRINT-DOES-NOT-SEE-SOCIAL-MEMORY-OR-BIOLOGY (rpg-planner adds it there).
- Outputs (kept, outside the repo): /mnt/data2/rpg-measure/single-trial-determinism/ac2_v2_out/. rows.jsonl sha256 02fbca4b5929c2e4…, summary.txt cbd414cef8852ef3… (every pillar, every key), summary.json 3875940fada0b88a…, controls.json, run_ids.txt, and the per-run end_state and quality reports.
- The table shows guarded pillars only (the pillars each test asserts). The tolerance is grade ±1 step AND score within max(0.05, 20% of the anchor), as in `simq_pillar_compare`. "in band" counts the k that pass both.

| key | guarded pillar | anchor | min / mean / max over k (sd) | in band of 8 | all guarded in band |
|---|---|---|---|---|---|
| frontier_extended s123 | COMBAT | B 0.2914 | 0.2450 / 0.2690 / 0.3333 (0.036) | 8 | 0/8 |
| | PROGRESSION | B 0.4241 | 1.1850 / 1.3445 / 2.0000 (0.285) | 0 | |
| | NARRATIVE | A 1.9898 | 2.0455 / 2.0652 / 2.1910 (0.051) | 8 | |
| frontier_extended s42 | NARRATIVE | S 2.2778 | 1.6533 / 1.8775 / 1.9095 (0.091) | 7 | 7/8 |
| frontier_living_world s123 | COMBAT | B 0.2308 | 0.2620 / 0.2696 / 0.2994 (0.015) | 6 | 6/8 |
| | NARRATIVE | A 1.8650 | 1.7487 / 1.8367 / 2.1000 (0.154) | 8 | |
| frontier_living_world s42 | SOCIAL | S 57.3150 | 65.95 / 74.37 / 76.58 (4.11) | 1 | 1/8 |
| frontier_marches s42 | NARRATIVE | S 3.1538 | 3.5450 / 3.6925 / 4.0100 (0.157) | 5 | 5/8 |
| generated_frontier_3_42 s123 | COMBAT | B 0.3402 | 0.3198 / 0.3302 / 0.3700 (0.018) | 8 | 0/8 |
| | NARRATIVE | A 1.7035 | 2.1777 / 2.2203 / 2.3719 (0.072) | 0 | |
| urban_political s123 1000t | ECONOMY | B 0.4966 | 0.4083 / 0.4512 / 0.4819 (0.029) | 8 | 2/8 |
| | SOCIAL | S 53.80 | 25.36 / 36.10 / 44.28 (6.65) | 2 | |
| urban_political s123 500t | COGNITION | no-data | no-data on all k | 8 | 8/8 |
| urban_political s42 1000t | SOCIAL | S 51.887 | 39.29 / 43.10 / 44.78 (2.02) | 7 | 7/8 |
| urban_political s42 200t | SOCIAL | S 37.305 | 39.79 / 40.55 / 41.09 (0.35) | 8 | 8/8 |
| urban_political selfmodel_probe s42 | SOCIAL | S 37.48 | 37.86 / 39.10 / 39.70 (0.53) | 8 | 0/8 |
| | WORLD | B 0.32 | 0.18 on every k (0.0) | 0 | |

- Reading (testing-planner, for the AC3 proposal; no ruling):
  - In 3 rows the guarded pillar is off the anchor on every k: FE s123 PROGRESSION, GF3_42 s123 NARRATIVE and selfmodel_probe WORLD (sd 0). That is a moved value, not spread, and each row already has an owner outside this ticket (Out of Scope).
  - In 6 rows the spread crosses the band edge: FLW s42 SOCIAL (1/8), urban s123 1000t SOCIAL (2/8, sd 6.65, the widest), marches NARRATIVE (5/8), FLW s123 COMBAT (6/8), FE s42 NARRATIVE (7/8) and urban s42 1000t SOCIAL (7/8). These are the candidates for a K-seed mean anchor or a spread-derived tolerance.
  - In 2 rows every k is in band: urban s123 500t COGNITION and urban s42 200t SOCIAL. One trial is enough there.
  - Cost: about 15 s per 200t run and about 50 s per 1000t run, per k, on this host.

**AC3, the owner's answer (2026-12-09).** The ask was #1045 7539047563. rpg-planner reviewed the values first and did not object to any row. The owner answered at 7539158794: "Re-anchor to 8-seed mean (Recommended)".
- The 6 seed-dependent rows are re-anchored to their 8-seed mean with today's tolerance. Urban s123 1000t SOCIAL becomes a grade-only check that names what it cannot see.
- The 3 moved-value rows stay with their owners, and the 2 stable rows are unchanged.
- rpg-planner's conditions go into the AC5 ticket: re-measure on the landing main head, or show that no commit since db574c48b reaches these rows; whichever of AC5 and lane A's S2a lands second re-anchors against the other; the grade-only row names its blind spot.

**AC5 closed (2026-12-10).** TCK-20261209-SIX-SEED-DEPENDENT-CORPUS-GRADE-ANCHORS-MOVE-TO-THEIR-EIGHT-SEED-MEAN landed the owner-approved test changes (5 anchors to their 8-seed mean on main cbe8613c4, urban s123 1000t SOCIAL and ECONOMY grade-only). The FLW s42 SOCIAL known-red entry (owner testing-planner, expiring 12-31) is retired at fe4d7b947: its test passes in the AC4 slow run (6/6; result #1045 7577482107, rpg-planner review 7577506486). The entry was never re-dated.

## Test Summary
- AC1 determinism check: MATCH (S9 #1045 7468972101 / 7468983742). AC2 spread: 88 runs + 1 repeat, all exit 0, positive control OK (S9 7525155287).
- The landing is tested under the child ticket TCK-20261209-SIX-SEED-DEPENDENT-CORPUS-GRADE-ANCHORS-MOVE-TO-THEIR-EIGHT-SEED-MEAN: 8-seed re-measure (48 cells), readers 313 passed, 55 passed with 82 skipped, 6/6 slow corpus tests passed (result #1045 7577482107).

## Files Changed
- This ticket and its stored artifacts only. The test, fixture and known-red changes are in the child ticket's PR (tests/simulation_quality/fixtures/grade_anchors.json, tests/unit/worldassembly/test_corpus_diversity.py, tools/test_architecture/slow_known_reds.yaml, tools/test_architecture/simq_reanchor.py).

## Completion Summary
The single-trial verdict flips were measured, not guessed: no determinism leak, an 8-offset spread for the 11 rows, and the owner's per-row answer ("Re-anchor to 8-seed mean"). The six seed-dependent rows now hold their 8-seed mean (urban s123 1000t SOCIAL and ECONOMY grade-only), and the FLW s42 SOCIAL known-red entry is retired before its 2026-12-31 expiry. Known limits: the 3 moved-value rows and the 2 stable rows were left with their owners, and 82 simulation_quality tests were skipped in the reader run (reasons not read).
