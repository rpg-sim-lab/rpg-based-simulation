---
status: historical
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261228-A-WORLD-CHECK-WARNS-BEFORE-A-RUN-WHEN-A-KIND-CANNOT-EAT-OR-BREED
phase: done
date: 2026-12-28
tags: [world, testing]
---

# TCK-20261228-A-WORLD-CHECK-WARNS-BEFORE-A-RUN-WHEN-A-KIND-CANNOT-EAT-OR-BREED

## Title
A short world check warns before a run when a kind cannot reach food or has no pair

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P3

## Route
R3

## Estimate
files 4; src 20-80; layers 1

## Request Summary
Owner approved the one simulation plan on 2026-12-28 (#1093 8152485659). Point 9. The world assembly already reports whether each kind has a way to food within reach (SURV-06). Missing: the walk on foot, prey for hunters, and a pair for a kind that breeds.

## Scope
1. For each kind in the assembled world: is there food it eats, or prey it hunts, that it can walk to.
2. For each kind that breeds: is there at least one pair that could have young.
3. The answer is a warning in the assembly report. It stops nothing.

## Out of Scope
- Changing any world, start number or birth pace.
- A check while the world runs.

## Acceptance Criteria
- A small world with food behind tiles nobody can stand on warns; the same world with a gap does not. (Written as "water and a bridge"; a river can be walked today, so water never cuts a world.)
- A kind with one body, or two of the same sex where that matters, warns; a kind that does not breed never does.
- The warnings of today's daily worlds are listed in the PR as they are.

## Related Tickets
- TCK-20261119-A-GENERATED-FRONTIER-WORLD-FALLS-BELOW-ITS-POPULATION-FLOOR-BY-TICK-800

## Related Docs
- docs/plans/systemic_world/simulation_master_plan.md (milestone 1)
- docs/world_rules/life-body/survival-needs.md (SURV-06)

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261228-A-WORLD-CHECK-WARNS-BEFORE-A-RUN-WHEN-A-KIND-CANNOT-EAT-OR-BREED/

## Related Code Areas
- src/worldassembly/
- src/worldbuilding/

## Assumptions / Open Questions
- Extend the report that exists; no second one.

## Durable state, lifecycle and clocks
None.

## Problem
A kind that cannot eat or breed is found only after a long run.

## Approach
Extend the assembly report.

## Revert Path
Revert the PR.

## Implementation Notes
- `need_path_report` rows gain `cut_off` and `pair`; `advisory` joins sentences with "; ". `src/engine/walking_areas.py` is one flood fill per report, with `static_obstruction` as the one test of a tile.
- A body on a tile that cannot be stood on stands in the areas beside it. Dead or inactive bodies count in `subjects` only.
- `_has_pair`: no sex exists in the model, so any two non-elder bodies of the kind in one area are a pair.
- Two existing tests in `test_biological_needs.py` use one human, a kind that breeds, so their expected `advisory` now carries "no pair that could have young" (the plan expected only the prey sentence to change).
- Fresh review (2026-12-29): in every compiled world of today the walking areas are one, so what the report adds there is prey, diet and the pair; the split is ready for terrain that blocks. The tool is run by hand; nothing calls it at assembly.

## Test Summary
Ruff (F, I), code health and import contracts pass; `tests/static` passes (226). The unit tests (2,211) ran with mypy: two reds, both the new prey scene, whose wolf and plant eater were built without a side and so counted as one people (a taboo). The scene now names their sides; the rerun on ff7c5ca85f passes (45 passed, 2 skipped, mypy clean).

The report ran over every world on 2026-12-29 (81 rows). Three warnings, all true and none a daily world's:
- `dungeon_crawl`, human: no inn, no food node and no prey; 6 of 6 bodies can walk to no food.
- `mechanic_scenario_combat_judgement_withdrawal`, goblin and orc: the same, one body each, and no pair. It is a one-fight scene.

## Files Changed
- `src/engine/walking_areas.py` (new)
- `src/engine/need_paths.py`
- `tools/need_path_report.py`
- `tests/unit/engine/test_need_paths_on_foot.py` (new)
- `tests/unit/engine/test_biological_needs.py`
- `tests/unit/tools/test_mechanism_registry_completeness_check.py`
- `docs/world_rules/life-body/survival-needs.md`

## Completion Summary
The need report warns when a hungry body can walk to no food it eats, and when a kind that breeds has no two bodies that could be a pair. The twelve daily worlds have no warning; three rows of two other worlds do. It is read by hand and stops nothing. Today only buildings block a walk, so the walking part finds nothing until terrain blocks.
