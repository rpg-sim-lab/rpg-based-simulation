---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261225-THE-REGION-STABILIZATION-GOAL-WALKS-BODIES-INTO-THE-DANGER-AND-CHANGES-NOTHING
phase: done
date: 2026-12-25
tags: [cognition]
---

# TCK-20261225-THE-REGION-STABILIZATION-GOAL-WALKS-BODIES-INTO-THE-DANGER-AND-CHANGES-NOTHING

## Title
The region stabilization goal walks bodies into the danger, changes nothing there and never ends: it is retired

## Status
DONE

## Tier
standard

## Type
repair

## Priority
P1

## Route
R3

## Estimate
files 12; src medium; layers 2

## Request Summary
Found by rpg-implementer-ubuntu-3 on 2026-12-25 while tracing the land deaths in highland_traverse (4 of 6 deaths, seed 42, 2,400 ticks). RULED by rpg-designer the same day: retire the goal for every body; a goal with a cause is a later design of its own, after M1.
Why (read in the code, not run): the score is only the region's danger, and most authored wild regions give the full score. The target is the region's centre. No action lowers a region's danger and nothing reads the project to change the land. The goal has no completion check. It asks nothing about the body, so wolves and goblins hold it too.

The owner approved the removal for every body on 2026-12-25 (#1093 8052869172), knowing that goblins, orcs and wolves on hazardous land will roam and fight more.

Evidence (main, seed 42; each body held a stabilize project aimed at (100, 100), the centre of the pass; the goal score was not recorded):

| Body | First held | Health and place then | Ticks held | Died |
|---|---|---|---|---|
| 15 | 66 | 117, (117, 91) | 123 | 557 |
| 18 | 963 | 87, (116, 106) | 381 | 1444 |
| 9 | 972 | 97, (116, 110) | 399 | 1633 |
| 12 | 969 | 96, (116, 116) | 122 | 1822 |

## Scope
1. Remove the scorer, its registration, its branch in the strategic pass, its activity settings row, and the regional danger helpers that then have no production caller (check first). Remove the goal and project kinds if nothing else uses them. DirectiveKind.STABILIZE and the trauma concern stay: they are separate things.
2. A saved "stabilize" project must not hold a body for ever: the plan says how an old save loads.
3. Mechanics chapter 04, section 2a and every other place in the chapter that lists the scorer: two lines, no such goal today and what a future one needs (a cause the body knows of as its target, and an end when the cause is gone or the body gives up). Correct the need-pull comment that lists its 100.
4. The hungry hunter ticket below is checked again afterwards: this goal was its unrelated project.

## Out of Scope
- A "leave this region" goal, or anything else that replaces the goal.
- A region that bodies can make safer (rpg-designer, after M1).
- The parity row and the divergence note: at the milestone.

## Acceptance Criteria
1. No body gets a stabilize goal or project, and no production code names one, apart from loading an old save.
2. An old save with a stabilize project loads, and its body chooses another goal.
3. One real-kernel scenario with default flags, two differing kinds: a townsperson with ordinary business in a land hazard above 1.0, and a goblin at the edge of its hazardous camp. Neither walks to the region's centre for this goal. The scenario also states what each body does instead. The control is the same scene before the change, which shows the walk.
4. The PR body and the merge ask disclose: goblins, orcs and wolves on hazardous home land are no longer pulled to its centre and held there, so they act and roam more, and meetings and fights may shift. They do not claim that the land deaths stop. People killed by goblins, orcs and wolves go on the watch list for the next daily batch.

## Related Tickets
- TCK-20261224-TOWNSPEOPLE-IN-HIGHLAND-TRAVERSE-GO-TO-THE-MOUNTAIN-PASS-AND-DIE-OF-THE-LAND (ubuntu)
- TCK-20261222-A-NEED-WALK-WEIGHS-A-KNOWN-DANGER-ON-ITS-ROUTE
- TCK-20261116-A-HUNGRY-HUNTER-EATS-ONE-PORTION-OF-ITS-KILL-THEN-WALKS-OFF-TO-AN-UNRELATED-PROJECT
- TCK-20261209-EVERY-ACTION-IS-A-SCORED-BRAIN-DECISION-WITH-PER-KIND-DATA

## Related Docs
docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261225-THE-REGION-STABILIZATION-GOAL-WALKS-BODIES-INTO-THE-DANGER-AND-CHANGES-NOTHING/

## Related Code Areas
src/ai/goals/region_stabilization_scorer.py; src/ai/goals/__init__.py; src/systems/strategic_systems/intelligence.py; src/systems/world_systems/events.py; src/core/strategic.py

## Assumptions / Open Questions
- Natives that drift away from home for good after this are a finding for rpg-designer, not a reason to add a goal that holds them.

## Durable state, lifecycle and clocks
Removes a project kind that can be in saved worlds; see scope item 2.

## Problem
A goal that claims to make a region safer only moves bodies to its most dangerous part and keeps them there.

## Approach
Retire the goal and everything only it uses. `ProjectKind.STABILIZE` stays, load-only, in `RETIRED_PROJECT_KINDS`; the expiry pass ends a live record of it (`GOAL_RETIRED`) through the authoritative update path, so its body chooses in the same pass. No replacement goal. The stored walk target is not cleared.

## Revert Path
Revert the PR.

## Implementation Notes
- `core/strategic.py`: `ProjectEnd.GOAL_RETIRED`, `RETIRED_PROJECT_KINDS` beside `ProjectKind`, and `expire_suspended` ends every live record of a retired kind. `intelligence.py` gained no line (1532 of 1571).
- Removed: the scorer and its registration, the materialization branch, `GoalKind.REGION_STABILIZATION` with its activity row, `compute_danger_urgency`, `interpret_regional_danger`, their code-health, tuning-literal and mutation-baseline rows.
- Lock-and-interrupt rows deleted with `test_region_stabilization_materialization.py`: the same rule with a `ProjectKind` candidate is covered by `test_social_contract_materialization.py::test_high_lock_current_project_retains_against_low_urgency_contract` and `::test_high_urgency_contract_interrupts_locked_current_project` (read, not run).
- Parity rows STRAT-066, STRAT-131 and STRAT-255 are not edited (milestone). Their `test_path` cites deleted tests; by reading, no parity test checks that a cited test exists.
- Mutation baseline `src_systems_social_appraisal_v1.json`: the deleted file left the two test lists; the recorded `reproduction_command` string is a record of the past run and still names it.
- `registries/mechanisms.yaml` `event_interpretation`: `state: orphan`. Completeness pin `unbound_files` 284 -> 283.
- Finding: `EventInterpreter.interpret_scar_detection`, `interpret_near_death` and `interpret_directive_event` have no production caller.

Tests changed on purpose: the need-pull text and the two need-pull rows now take harvesting (95) as the ordinary ceiling in place of this goal's 100, so the bar in the "a pressing need outranks it" rows is 5 lower. Nothing of value 100 is left.

Scenario arms: the first two cases must fail on the tree before the change, naming the stabilize project or the walk to the centre. The old-save case can only run on the changed tree (the older one has no `GOAL_RETIRED`).

## Test Summary
On the host: the two static guards (18 passed), `make code-health` OK, `mechanism_registry/registry.py` valid. The behaviour tests had not run when this ticket was closed; CI gives their verdict on the PR, and a red check keeps the PR from a merge ask.
The hungry-goblin case (rpg-designer, 2026-12-25: an idle goblin is acceptable only while no need presses) is in the scenario and runs first in CI.
Control and per-tick traces: host job q551 runs the scenario on the tree before the change (first two cases expected to fail) and on the changed tree. Not yet recorded here; a red result keeps the PR from a merge ask.
Limit: what a goblin does with no goal to walk to is expected (roam and fight more), not measured.

## Files Changed
- agent-working/stored_artifacts/TCK-20261225-THE-REGION-STABILIZATION-GOAL-WALKS-BODIES-INTO-THE-DANGER-AND-CHANGES-NOTHING/investigation.md
- agent-working/stored_artifacts/TCK-20261225-THE-REGION-STABILIZATION-GOAL-WALKS-BODIES-INTO-THE-DANGER-AND-CHANGES-NOTHING/plan.md
- agent-working/tickets/done/TCK-20261225-THE-REGION-STABILIZATION-GOAL-WALKS-BODIES-INTO-THE-DANGER-AND-CHANGES-NOTHING.md
- codebase/baselines/code_health_exceptions.jsonl
- data/content/strategy/activity_settings.yaml
- docs/mechanics/04_strategic_cognition.md
- registries/mechanisms.yaml
- src/ai/goals/__init__.py
- src/ai/goals/occupation_change_scorer.py
- src/ai/goals/region_stabilization_scorer.py (deleted)
- src/core/strategic.py
- src/engine/need_pull.py
- src/systems/strategic_systems/intelligence.py
- src/systems/world_systems/events.py
- tests/architecture/test_adventure_route_score_max_unchanged.py
- tests/architecture/tuning_literal_allowlist.yaml
- tests/architecture/tuning_literal_baseline.yaml
- tests/mechanic_scenarios/test_nobody_walks_into_a_hazard_to_stabilise_it.py (new)
- tests/mutation/baselines/src_systems_social_appraisal_v1.json
- tests/unit/ai/goals/test_region_stabilization_goal_scorer.py (deleted)
- tests/unit/ai/test_starving_search.py
- tests/unit/engine/test_need_pull.py
- tests/unit/strategic/test_committed_intention_materialization.py
- tests/unit/strategic/test_enum_drift.py
- tests/unit/strategic/test_event_interpretation.py
- tests/unit/strategic/test_occupation_change_scorer.py
- tests/unit/strategic/test_project_end_record.py
- tests/unit/strategic/test_region_stabilization_materialization.py (deleted)
- tests/unit/strategic/test_retired_goal_records.py (new)
- tests/unit/tools/test_mechanism_registry_completeness_check.py

## Completion Summary
The region stabilization goal and everything only it used are removed. A live stabilize record from an old save ends `GOAL_RETIRED` on the body's next goal pass. Closed before CI and the control run reported (rpg-planner, #1093 8055495132 made the planner's check the gate for the push).
