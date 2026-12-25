---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261224-TOWNSPEOPLE-IN-HIGHLAND-TRAVERSE-GO-TO-THE-MOUNTAIN-PASS-AND-DIE-OF-THE-LAND
phase: open
date: 2026-12-24
tags: []
---

# TCK-20261224-TOWNSPEOPLE-IN-HIGHLAND-TRAVERSE-GO-TO-THE-MOUNTAIN-PASS-AND-DIE-OF-THE-LAND

## Title
Townspeople in highland_traverse go to the mountain pass and die of the land: find what sends them there

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 2; src none; layers 1 (the investigation; a fix gets its own estimate)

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
None: an investigation.

## Problem
highland_traverse, seed 42, 2400 ticks: 14 HAZARD deaths on main 0818fa933 and 6 with #1304 (5 townspeople and 1 merchant, ticks 557 to 2,128), all in mountain_pass_zone, level 2.5. The town itself is at level 0.

## Approach
Trace the bodies that die through the real kernel, then remove the suspected cause in a control run.

## Revert Path
Nothing to revert.

## Implementation Notes
## Test Summary
## Files Changed
## Completion Summary
