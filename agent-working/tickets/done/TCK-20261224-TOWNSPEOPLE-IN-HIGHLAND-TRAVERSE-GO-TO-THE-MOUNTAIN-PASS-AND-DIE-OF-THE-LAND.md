---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261224-TOWNSPEOPLE-IN-HIGHLAND-TRAVERSE-GO-TO-THE-MOUNTAIN-PASS-AND-DIE-OF-THE-LAND
phase: done
date: 2026-12-24
tags: []
---

# TCK-20261224-TOWNSPEOPLE-IN-HIGHLAND-TRAVERSE-GO-TO-THE-MOUNTAIN-PASS-AND-DIE-OF-THE-LAND

## Title
Townspeople in highland_traverse go to the mountain pass and die of the land: find what sends them there

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Route
R3

## Estimate
files 8; src 1-50; layers 3 (fixed with its sibling)

## Request Summary
In highland_traverse people of the town keep dying of hazardous land outside the town, also after the drain became slow (#1304). Nobody has looked at why they walk or stand there.

## Scope
- For each HAZARD death of a townsperson in highland_traverse: which goal and task took the body into mountain_pass_zone, how long it stayed, and what it did there.
- Name the cause: a goal target inside the region (which kind), a route through it, a tactical step, or a body that has nothing to do and stays.
- Say whether the body had any signal that the land hurts it, and whether anything reads that signal.
- Recommend one next step, with the owner of the rule.

## Out of Scope
- Hazard-aware path and goal scoring (feature work, held; ENV-08 alternatives) and the per-body tolerance (TCK-20261212-EACH-BODY-HAS-A-HAZARD-TOLERANCE).
- Any hazard level or drain value.
- Steps chosen in a fight that enter a hazard cluster (TCK-20261020-ENGAGE-BRACKETING-MOVES-WALK-A-GROUP-INTO-A-HAZARD-CLUSTER).

## Acceptance Criteria
- Every townsperson HAZARD death of one highland_traverse run (2400 ticks, seed 42, main after #1304) has a row: body, ticks in the region, goal, task, cause of the stay.
- The dominant cause is shown by a control run in which only that cause is removed.
- The recommendation is with rpg-planner; no rule is changed here.

## Related Tickets
- TCK-20261204-TERRAIN-HAZARD-DRAIN-KILLS-WITHIN-SECONDS-NOT-OVER-A-CAMPAIGN (#1304, the source of the counts)
- TCK-20261212-EACH-BODY-HAS-A-HAZARD-TOLERANCE
- TCK-20261020-ENGAGE-BRACKETING-MOVES-WALK-A-GROUP-INTO-A-HAZARD-CLUSTER

## Related Docs
- docs/mechanics/05_world_evolution.md (Hazard Impacts)
- docs/world_rules/space-environment/environment.md (ENV-08)

## Related Stored Artifacts
None yet.

## Related Code Areas
- src/world/environment.py
- src/ai/goals/scorers.py

## Assumptions / Open Questions
- One seed only. The counts come from the author of #1304 and were not rerun by the planner.
- Known before this ticket: goals and steps do not weigh the hazard of the ground. That explains why nobody avoids the pass, not why people go there.

## Durable state, lifecycle and clocks
None: a content value and an assembly refusal.

## Problem
highland_traverse, seed 42, 2400 ticks: 14 HAZARD deaths on main 0818fa933 and 6 with #1304 (5 townspeople and 1 merchant, ticks 557 to 2,128), all in mountain_pass_zone, level 2.5. The town itself is at level 0.

## Approach
Trace the bodies that die through the real kernel, then remove the suspected cause in a control run.

Covers: every region that declares a CITY place, in any composition.

## Revert Path
Revert the pull request.

## Implementation Notes
Same cause and same pull request as TCK-20261225-HAZARD-DEATHS-IN-HIGHLAND-TRAVERSE-HARDLY-FELL-AFTER-THE-SLOWER-DRAIN, where the probes, the second finding (TCK-20261225-THE-REGION-STABILIZATION-GOAL-WALKS-BODIES-INTO-THE-DANGER-AND-CHANGES-NOTHING) and the limits are written. The world's town_center was (0, 0) because its hometown was typed "settlement", so walks "to town" crossed the pass. No body held a task or intent that named the pass; all entered holding the target (0, 0). Nothing tells a body the land hurts it except REGION_STABILIZATION, which sends it to the pass's centre.

| body | died | ticks in pass | goals held inside (ticks) |
|---|---|---|---|
| 15 | 557 | 505 | RECOVER 371, STABILIZE 120 |
| 16 | 1308 | 504 | REACH_LOCATION 361, RESOLVE_BLOCKER 120 |
| 18 | 1444 | 498 | STABILIZE 380, TOWN_RETURN 101 |
| 9 | 1633 | 515 | STABILIZE 401, HUNGER 79 |
| 12 | 1822 | 521 | RESOLVE_BLOCKER 140, STABILIZE 120, TOWN_RETURN 113, HUNGER 88 |
| 14 | 2334 | 557 | TOWN_RETURN 280, FATIGUE 160, RECOVER 87 |
## Test Summary
Control run (only the town centre moved): 13 of 13 alive, 0 entries; main: 5 of 13. Tests are listed in TCK-20261225-HAZARD-DEATHS-IN-HIGHLAND-TRAVERSE-HARDLY-FELL-AFTER-THE-SLOWER-DRAIN. Known gap: seed 123 not run.
## Files Changed
As in TCK-20261225-HAZARD-DEATHS-IN-HIGHLAND-TRAVERSE-HARDLY-FELL-AFTER-THE-SLOWER-DRAIN.
## Completion Summary
Cause found and removed. The recommendation went to rpg-planner and is applied. A body with other business in the pass can still die of the land.
