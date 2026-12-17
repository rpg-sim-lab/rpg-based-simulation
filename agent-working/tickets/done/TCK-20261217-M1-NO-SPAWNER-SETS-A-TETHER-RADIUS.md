---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261217-M1-NO-SPAWNER-SETS-A-TETHER-RADIUS
phase: done
date: 2026-12-17
tags: []
---

# TCK-20261217-M1-NO-SPAWNER-SETS-A-TETHER-RADIUS

## Title
Item 6 stage R1: no spawner sets a tether radius; a kind keeps its declared home_range, and drifting back to it is after M1

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Request Summary
Stage R1 of item 6 (child of TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES). The kernel spec replaced the camp tether with a home range. The owner picked option C (#1093 7799757328): delete the per-spawn tether numbers only, keep `home_range` in data, move drift-back to after M1 with a disclosure line.

## Route
R3

## Estimate
files 12; src 1-150; layers 2

## Problem
(Written at close.) Three spawn paths set a tether radius from a number of their own, beside the `home_range` a kind declares in data. The kernel spec replaced the camp tether with a home range.

## Approach
(Written at close.) Delete the three numbers, keep `home_position` and the declared `home_range`, and disclose that nothing reads the range as a bound in M1.
Covers: every spawn path in `src/` that sets a leash radius from a number (literal scan: head 0, base 3).

## Revert Path
(Written at close.) Revert the PR; the three spawn paths set their radius again. No state field or migration changes.

## Scope
1. `EntityGenerator.spawn_monster`, `spawn_magical_demonic_entity` and `spawn_goblin` set `home_position` and no `leash_radius`.
2. `worldbuilding/camp_food.py`: the 8-tile figure is a plain food radius (`CAMP_FOOD_RADIUS`), no longer described as a leash.
3. Disclosure: divergence 2.276, known_limitations, the epic's item 12 lines, WORLD-074, kernel spec R1 note.

## Out of Scope
- R1b, R1c, `RETURN_TO_RANGE`, home at the camp position, range as a bound (after M1).
- Deleting the dormant leash code (`LeashService`, `leash_return_update`, `LEASH_RETURN`, `way_in_range`).

## Acceptance Criteria
- No leash radius is set from a number in `src/`.
- Every gate world's state is unchanged, with a positive control that does change.
- The limit is disclosed.

## Related Tickets
- TCK-20261109-M1-RETIRE-ROLE-KIND-AND-FACTION-NAME-BRANCHES-IN-STAGES (parent)
- TCK-20261201-M1-PLACES-SLICE-0-SPECIES-HOME-RANGE-AND-A-HOME-POSITION-AT-PLACEMENT

## Related Docs
- docs/plans/systemic_world/m1_kernel_spec_items_2_6.md
- docs/guidelines/intentional_divergences.md (2.276)
- docs/engine/known_limitations.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261217-M1-NO-SPAWNER-SETS-A-TETHER-RADIUS/

## Related Code Areas
src/systems/world_systems/generator.py, src/worldbuilding/camp_food.py

## Assumptions / Open Questions
- Test expectation change approved by rpg-planner under #1093 7799757328: `test_spawned_entity_validity.py` `leash_radius > 0` became `== 0`.

## Durable state, lifecycle and clocks
No new durable state or clock. `navigation.leash_radius` stays in the state (and its hash); no spawner writes it now.

## Implementation Notes
- No body keeps to or drifts back to a range in M1; `home_range` is declared and nothing reads it as a bound.

## Test Summary

R1, job q87 (kit `leash-r1/r1_kit_v1.sh` sha256 82bc665ec53e1500738f0b8c92ea1461fb548b3fd94af8f8507311cac18d36de, head c30251ecb, base 3699fa408), rc 0, no failed step, accepted by rpg-planner 2026-12-17.
- Positive control (certification goblin path): leash 10.0 to 0.0, state hash differs. Literal scan: head 0, base 3.
- Per-tick state hashes, 3 gate worlds x seeds 42/123/456 x 1000 ticks: all 9 equal.
- Reds by id, none from this change: `test_gate_validity_checks_fire_through_the_real_kernel.py::test_v5_fires_for_an_alive_entity_that_acts_outside_the_world_extent` and `test_kernel_run_output_stays_out_of_data_runs.py::test_a_kernel_on_a_mocked_rng_writes_no_run_folder_into_the_real_data_runs` pass alone on head and base; `test_generate_registry.py::TestRealDocsTree::test_check_flag_detects_no_drift_against_real_registry` fails on both arms in the scratch tree, and `generate_registry.py --check` is in sync in the worktree.
- 66 @slow tests, all with a result. Import contracts 17 kept, mypy 0 new, code health identical to base.
- After q87: ed904ca4d adds annotations and a docstring to the two spawn tests (accepted without a rerun); ruff against main shows no new row.
- Plan-stage design review not triggered: R1 deletes per-spawn tether numbers; no new durable record, field or shared mechanism (rpg-planner 2026-12-17).
- After q89, at 4d610a99d: `tests/architecture/test_no_name_switches_in_decision_paths.py` (#1156), 83 passed.
- PR #1158 review (comment 7801600446): docs, data comments and one test name fixed, no `src/` change; the `goblin_camp_forage` description field is left as is (it moves the module fingerprint), noted in the parent ticket. `test_camp_has_wild_food_in_range.py`: 26 passed.

## Files Changed
- src/systems/world_systems/generator.py, src/worldbuilding/camp_food.py
- tests/unit/world/test_spawned_entity_validity.py, tests/unit/worldbuilding/test_camp_has_wild_food_in_range.py
- docs: intentional_divergences.md, known_limitations.md, world_dynamics.yaml (WORLD-074), m1_kernel_spec_items_2_6.md, REGISTRY.yaml

## Completion Summary
The three spawn-path tether numbers are gone. The gate worlds are unchanged tick for tick. Returning to range is after M1.
