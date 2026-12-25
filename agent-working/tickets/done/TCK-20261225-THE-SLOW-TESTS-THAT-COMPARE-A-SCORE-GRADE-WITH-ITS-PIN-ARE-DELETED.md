---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261225-THE-SLOW-TESTS-THAT-COMPARE-A-SCORE-GRADE-WITH-ITS-PIN-ARE-DELETED
phase: done
date: 2026-12-25
tags: [testing]
---

# TCK-20261225-THE-SLOW-TESTS-THAT-COMPARE-A-SCORE-GRADE-WITH-ITS-PIN-ARE-DELETED

## Title
The 15 slow tests that compare a score grade with its pin are deleted

## Status
DONE

## Tier
standard

## Type
chore

## Priority
P2

## Route
R1

## Estimate
files 8; src none; layers 1

## Request Summary
Source: owner decision #1093 8052442722, point 2 (2026-12-25). Status: ready.

The 15 `*_grade_stability` tests each run one world once and compare one to three scores with the pins that the SimQ nightly also uses. In slow run 51554069710 they took 6.5 of 189 test minutes, and 4 were red.

## Scope
1. Delete the 15 tests from the corpus diversity test file, and the helpers and imports that only they used. The two population tests and every test that is not slow stay as they are.
2. Lower the minimum number of tests in the Makefile target `simq-corpus-diversity-slow-isolated` to the number that is really collected after the change. The check itself stays: too few tests is still an error.
3. Remove their entries from the list of known slow reds. Entries of other tests stay.
4. Update the tests and tools that name them: the audit-mode guard over that file, the CI isolation test, the resource budget test, the held-rows map and any other hit of `grade_stability`. Recorded fixtures of old test output stay as they are.
5. Docs that describe the tests as live get one line with the owner id. Dated results in them stay.
6. Close TCK-20261221-SIMQ-ROUTING-COGNITION-SCORES-FROM-THREE-EVENTS-AND-TURNS-THE-CORPUS-DIVERSITY-SLOW-TEST-RED in the same PR, as agreed by its owner rpg-planner (2026-12-25): its two tests, their known-red entries, the exemption pin in `tests/unit/tools/test_slow_regression_report.py` and the lint pin `RETIRED_AT_THE_COMBINED_REANCHOR` go, the last one only as far as it names deleted tests. The closing note says that the first merge that moved the score was not searched for, and that the `min_events` question is not answered. That question becomes one line in TCK-20261223-SIMQ-PINS-ARE-RE-MEASURED-ONCE-ON-MAIN-AFTER-THE-ITEM-8-LANDING-CHAIN: is a pillar with exactly `min_events` events a real score or noise?

## Out of Scope
- The pins and their file. They wait for the milestone.
- The population tests, and the other slow reds.
- `docs/parity_ledger/`: an entry that names one of these tests as its `test_path` is reported to testing-planner, not edited.

## Acceptance Criteria
1. No collected test has `grade_stability` as the kind of test in its name, and the target runs with the new minimum. The ticket gives the number collected before and after.
2. The guard that every engine run in that file uses audit mode still fails for a call without it, or is removed with its reason when no such call is left.
3. A table in the ticket: each deleted test, its run and pillars, and the row of the nightly that covers it.
4. The tests that read the known-reds list, the Makefile target and the slow workflow pass.

## Related Tickets
- TCK-20261225-THE-SIMQ-NIGHTLY-GOES-RED-ONLY-FOR-A-DRAMATIC-CHANGE-OR-A-FAILED-RUN

## Related Docs
- `docs/testing/regression_policy.md`

## Related Stored Artifacts
None.

## Related Code Areas
- `tests/unit/worldassembly/test_corpus_diversity.py`
- `tools/test_architecture/slow_known_reds.yaml`
- `Makefile`

## Assumptions / Open Questions
- What is lost: a red when one score leaves its pin. The nightly still lists that.
- A crash in one of these runs stays visible, because the nightly counts it as a failed run.

## Durable state, lifecycle and clocks
None.

## Problem
These tests turn red when a game change moves a score, which every game change does.

## Approach
Delete them and lean on the nightly, which runs the same worlds, seeds and lengths in the same mode.

## Revert Path
Revert the commit.

## Implementation Notes
Deleted: the 15 tests, `_audit_cognition` and one constant that only they used. The other pillar helpers stay, because non-slow tests of the same file exercise them.
Nine known-red entries removed, with the pins in `test_slow_regression_report.py` that named deleted tests (the owner-exemption pins and `RETIRED_AT_THE_COMBINED_REANCHOR`, whose three remaining names were all deleted tests), and the real-entry text test in `test_known_reds.py` (no real entry with message texts is left for it to read).
The audit-mode guard over the corpus file is removed: no `_run_engine` call is left in that file. The other audit-mode tests stay.
Two one-off kits deleted as their own commit (testing-planner, 2026-12-25): `tools/rpg_measure/gate_rerun_{launch.sh,manifest.json,spy.py,summary.py}`, `tools/rpg_measure/cognition_rerun_{launch.sh,manifest.json,summary.py,tally_spy.py}` and their two test files; main at 108685e7c still holds all ten. `held_rows_reanchor` is unchanged: it reads and runs its own frozen base commit.
Parity ledger not edited: no entry uses a deleted test as `test_path`; INFRA-272 names them in `v2_evidence` and `support_boundary`, INFRA-273 in `support_boundary` (reported to testing-planner).

Every run is still made and compared by the SimQ nightly, at offset 0 in audit mode:

| Deleted test (`test_..._grade_stability`) | Pillars it checked | Nightly row (key of `grade_anchors.json`) |
|---|---|---|
| urban_political_seed123_500t_cognition | COGNITION | urban_political_seed123_500t |
| simq_routing_test_seed42_500t_cognition | COGNITION | simq_routing_test_seed42_500t |
| simq_routing_test_seed42_1000t_cognition | COGNITION | simq_routing_test_seed42_1000t |
| hero_guild_routing_seed42_1000t_cognition | COGNITION | hero_guild_routing_seed42_1000t |
| unit_selfmodel_pilot_seed42_1000t_cognition_economy_narrative | COGNITION, ECONOMY, NARRATIVE | unit_selfmodel_pilot_seed42_1000t |
| urban_political_seed42_1000t_social | SOCIAL | urban_political_seed42_1000t |
| urban_political_seed123_1000t_social_economy | ECONOMY, SOCIAL | urban_political_seed123_1000t |
| urban_political_selfmodel_probe_seed42_200t_social_world | SOCIAL, WORLD | urban_political_selfmodel_probe_seed42_200t |
| generated_frontier_3_42_seed123_200t_combat_narrative | COMBAT, NARRATIVE | generated_frontier_3_42_seed123_200t |
| urban_political_seed42_200t_social | SOCIAL | urban_political_seed42_200t |
| frontier_extended_seed42_200t_narrative | NARRATIVE | frontier_extended_seed42_200t |
| frontier_extended_seed123_200t_combat_progression_narrative | COMBAT, PROGRESSION, NARRATIVE | frontier_extended_seed123_200t |
| frontier_living_world_seed42_200t_social | SOCIAL | frontier_living_world_seed42_200t |
| frontier_living_world_seed123_200t_combat_narrative | COMBAT, NARRATIVE | frontier_living_world_seed123_200t |
| frontier_marches_seed42_200t_narrative | NARRATIVE | frontier_marches_seed42_200t |

## Test Summary
- Collected slow tests of the corpus file: 32 before, 17 after; `grade_stability` 15 before, 0 after. The slow tests themselves were not run.
- Host job q533 (kit sha 3b57c45f5fce, head db8ca8d47): 10787 passed, 10 failed, 34 skipped, 46 deselected, 1 xfailed.
- One failure was this change: the slow workflow shape test still expected the floor of 32. Fixed to 17.
- The other 9 are in files this change does not touch and come from the run: assertions that the real data path holds no `tmp` (the run tree sat under a temporary folder; one of them nested in another test), and the per-test time limit.
- After the fix, run outside the host queue (no `src` import): `test_ci_slow_workflow_shape.py` and `test_corpus_diversity_ci_isolation.py`, 29 passed. testing-planner accepted this in place of a rerun of the full lanes.

## Files Changed
- `tests/unit/worldassembly/test_corpus_diversity.py`, `Makefile`, `tools/test_architecture/slow_known_reds.yaml`.
- Tests that named deleted tests or the old minimum: `test_slow_regression_report.py`, `test_known_reds.py`, `test_anchors_audit_mode.py`, `test_corpus_diversity_ci_isolation.py`, `test_ci_slow_workflow_shape.py`, `test_conftest_resource_budget.py`.
- `docs/testing/regression_policy.md`, `docs/simulation_quality/eval_matrix_results.md`.
- The ten one-off kit files listed above, deleted.
- TCK-20261221 closed; a note added to TCK-20261223.

## Completion Summary
The 15 tests are deleted and the nightly compares the same runs. Every deleted test's key is in `grade_anchors.json`. The isolated lane now requires 17 tests.
