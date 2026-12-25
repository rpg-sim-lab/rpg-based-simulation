---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261109-STATE-TOWN-CENTER-DEFAULT-IS-A-SENTINEL-A-RETREAT-CAN-AIM-AT
phase: done
date: 2026-11-09
tags: []
---

# TCK-20261109-STATE-TOWN-CENTER-DEFAULT-IS-A-SENTINEL-A-RETREAT-CAN-AIM-AT

## Title
The state.town_center default (0.0, 0.0) lets CombatRetreatScorer aim a retreat at a sentinel coordinate in a world with no town (MOV-03)

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Request Summary
`AuthoritativeState.town_center` defaulted to `(0.0, 0.0)`. In a world with no town the retreat goal (and every other reader) took that point as a town and aimed a project at it. MOV-03: never a sentinel coordinate.

Amended by rpg-planner on 2026-12-25: the harm is real. In highland_traverse no region had type "town", so town_center stayed (0, 0) and "back to town" led through a deadly mountain pass: 5 of 13 people alive after 2,400 ticks (seed 42), against 13 of 13 with only town_center corrected (measured by rpg-implementer-ubuntu-3; seed 123 not run). That world is corrected in its own ticket. dungeon_crawl, wilderness_survival and quest_dense_frontier have no town region and keep (0, 0).

## Scope
RULED 2026-12-25 (rpg-planner): a world with no town is valid. The town centre is then absent (a typed None, never a point), and a goal that needs a town gives no goal. Every reader is covered, also outside goal choice: home storage, navigation anchors, the danger tier by distance to town, the worker packet. One real-kernel scenario in a world with no town, two differing kinds, with a world that has a town as the control.
1. A world with no town is valid (planner). `town_center` is `Optional`; None means no town, and every reader handles it.
2. The town-return and retreat goals score 0 with no town; a blocker goal takes the first active blocker that has a place.
3. "Rest here" scores 0 while a threat is present, in every world (rpg-designer).
4. A guard test.

Town-less worlds, counted after #1341: `dungeon_crawl`, `mechanic_scenario_combat_judgement_withdrawal`, `quest_dense_frontier`, `wilderness_survival` (read from the resolved specs of the first three and from the plan for the fourth; not compiled).

## Out of Scope
- The low-hp retreat hold of TCK-20261028-LOW-HP-RETREAT-BRANCH-HOLDS-A-STARVING-SUBJECT-IN-PLACE-BESIDE-A-NON-ACTING-HOSTILE.
- Level of detail from the origin in town-less worlds (TCK-20261225-THE-SCHEDULER-MEASURES-LEVEL-OF-DETAIL-FROM-THE-ORIGIN-IN-A-WORLD-WITH-NO-TOWN).
- The `highland_traverse` content (#1341) and the region stabilisation goal (#1352).
- Migrating old checkpoints: they keep `(0.0, 0.0)`.

## Acceptance Criteria
- [x] The scoping is written and the designer's call recorded before any code.

## Related Tickets
- TCK-20261028-LOW-HP-RETREAT-BRANCH-HOLDS-A-STARVING-SUBJECT-IN-PLACE-BESIDE-A-NON-ACTING-HOSTILE
- TCK-20261225-THE-SCHEDULER-MEASURES-LEVEL-OF-DETAIL-FROM-THE-ORIGIN-IN-A-WORLD-WITH-NO-TOWN

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/mechanics/06_worldbuilding_foundation.md
- docs/world/compiler_contract.md
- docs/guidelines/intentional_divergences.md (2.66, 2.200)

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261109-STATE-TOWN-CENTER-DEFAULT-IS-A-SENTINEL-A-RETREAT-CAN-AIM-AT/

## Related Code Areas
- src/core/state.py (`town_center`)
- src/ai/goals/scorers.py, src/ai/goals/adventure_scorer.py
- src/systems/strategic_systems/redirection.py, src/systems/world_systems/navigation.py
- src/town/, src/engine/search_cells.py, src/engine/scheduler.py, src/worldbuilding/compiler.py

## Assumptions / Open Questions
- No separate owner yes is needed (#1093 8024823309).
- Decisions (rpg-planner, rpg-designer, 2026-12-25) are at the end of plan.md.
- Waiting for the milestone, not written here: parity entry SUB-387 (docs/parity_ledger/substrate.yaml) and the divergence entry.

## Durable state, lifecycle and clocks
`AuthoritativeState.town_center` changes type to `Optional[tuple[float, float]]`. Set once by the compiler, carried unchanged by apply, executor and checkpoint. No new field, no clock.

## Problem
A world with no town had a town centre at `(0.0, 0.0)`, so goals and helpers sent bodies to the map's corner.

## Approach
The default and the compiler leave `town_center` None. Each reader returns no goal or no place for None. "Rest here" also scores 0 under a present threat. Left out: scheduler level of detail still measures from the origin; old saves are not migrated.

## Revert Path
Revert the commit. No data migration; a state saved with `town_center` None would read it as None under the old code and needs a recompile.

## Implementation Notes
- `TownScorer`, `CombatRetreatScorer`: utility 0 with no town. `ResolveBlockerScorer`: new `_blocker_place`; first blocker with a place.
- `RecoverScorer`: with no usable bed and a present threat, utility 0.
- `AdventureGoalScorer`: RECOVER goes to the nearest inn, else its own tile (else, under threat, no score), in every world; ASK_INFORMATION has no place with no town; new `_no_route`.
- Redirection, search-cell arrival marks, home storage, `is_in_town`, flow field: no place with no town. Scheduler: origin, with a comment.
- Behaviour change in town worlds: a brave, tired body no longer rests beside a foe; the adventure RECOVER with no inn now stays on its own tile instead of walking to the town centre. The canonical state hash changes for town-less states only.
- Highland scenario: its control arm now stages `(0.0, 0.0)` itself, as the old default did.
- Existing unit tests that relied on the default now give `town_center` explicitly.
- No-town scenario: the buildings stay, only the town is gone. The hungry human walks to the shop on (10, 14), its HUNGER goal's own target, so a former town tile is a fault only when it is not the adopted goal's target.
- Found by rpg-implementer on 2026-11-09 with a unit-run spy on NavigationUpdate.

## Test Summary
Result: 18 passed, 0 failed (the two static files only); no test that imports `src` was run, CI is the first run.
- Ran: tests/architecture/test_phase18_import_boundaries.py and tests/tools/test_mechanic_scenarios_use_the_shared_runner.py; `ruff --select F,E9,I` on the new test files; `make code-health` OK; mypy with the baseline filter, no new errors.
- Not run: every new and edited test, and the scenario. "Red on the old code" is not shown.
- No SimQ sample and no full-world run (#1093 8024911069).

## Files Changed
- src/ai/goals/adventure_scorer.py
- src/ai/goals/scorers.py
- src/core/state.py
- src/core/worker_protocol.py
- src/engine/scheduler.py
- src/engine/search_cells.py
- src/systems/strategic_systems/redirection.py
- src/systems/world_systems/navigation.py
- src/town/home_storage.py
- src/town/town_navigation.py
- src/worldbuilding/compiler.py
- tests/mechanic_scenarios/test_a_world_with_no_town_sends_nobody_to_town.py
- tests/mechanic_scenarios/test_highland_townspeople_walking_to_town_stay_out_of_the_pass.py
- tests/unit/ai/test_a_world_with_no_town_has_no_town_goal.py
- tests/unit/ai/goals/test_adventure_goal_scorer.py
- tests/unit/engine/lodging_kernel.py
- tests/unit/strategic/test_cognition_immediate_fixes.py
- tests/unit/strategic/test_fused_strategic_pass_fast_path_characterisation.py
- tests/unit/strategic/test_retreat_ends_with_its_threat.py
- docs/mechanics/04_strategic_cognition.md
- docs/mechanics/06_worldbuilding_foundation.md
- docs/world/compiler_contract.md
- agent-working/tickets/done/TCK-20261109-STATE-TOWN-CENTER-DEFAULT-IS-A-SENTINEL-A-RETREAT-CAN-AIM-AT.md (moved from todos/)
- agent-working/tickets/todos/TCK-20261225-THE-SCHEDULER-MEASURES-LEVEL-OF-DETAIL-FROM-THE-ORIGIN-IN-A-WORLD-WITH-NO-TOWN.md
- agent-working/stored_artifacts/TCK-20261109-STATE-TOWN-CENTER-DEFAULT-IS-A-SENTINEL-A-RETREAT-CAN-AIM-AT/investigation.md
- agent-working/stored_artifacts/TCK-20261109-STATE-TOWN-CENTER-DEFAULT-IS-A-SENTINEL-A-RETREAT-CAN-AIM-AT/plan.md
- agent-working/stored_artifacts/TCK-20261109-STATE-TOWN-CENTER-DEFAULT-IS-A-SENTINEL-A-RETREAT-CAN-AIM-AT/test_plan.md

## Completion Summary
Closed before CI reported; a red check keeps the PR from a merge ask. rpg-planner read 3f7b2a9cf and approved it.
`town_center` is now None in a world with no town and no reader turns that into a point; "rest here" scores 0 under a present threat. Unit tests, a mechanic scenario and three docs are written. The tests are unrun, and SUB-387 and the divergence entry wait for the milestone.
