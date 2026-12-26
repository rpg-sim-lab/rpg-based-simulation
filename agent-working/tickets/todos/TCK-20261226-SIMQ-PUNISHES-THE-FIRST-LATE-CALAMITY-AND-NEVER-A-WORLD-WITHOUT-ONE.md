---
status: active
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261226-SIMQ-PUNISHES-THE-FIRST-LATE-CALAMITY-AND-NEVER-A-WORLD-WITHOUT-ONE
phase: open
date: 2026-12-26
tags: []
---

# TCK-20261226-SIMQ-PUNISHES-THE-FIRST-LATE-CALAMITY-AND-NEVER-A-WORLD-WITHOUT-ONE

## Title
The world score punishes the first late calamity and never a world without one

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P3

## Route
R2

## Estimate
files 3; src S; layers 1

## Request Summary
The world scorer takes points for "no calamity in 500 ticks" and "no region changed in 1000 ticks", but only inside the branch that handles such an event. So a world with no such event never loses the points, and the first late event is scored as the fault, in place of its own good score. Found by the lead, 2026-12-26; read by rpg-planner on main 1501e70d4, not run.

## Scope
1. The two deductions are made when the window ends without the event, once per run, whatever other event arrives; an event scores as itself.
2. Look for the same shape in the other scorers and list what is found.
3. Lands together with the next SimQ re-pin at a milestone, not before: it moves the world scores of quiet worlds.

## Out of Scope
New weights. A re-pin of its own.

## Acceptance Criteria
- [ ] A run with no calamity and no changed region loses both deductions once; a run with an early one loses neither.
- [ ] A late first event gets its own score.

## Related Tickets
None.

## Related Docs
- docs/simulation_quality/

## Related Stored Artifacts
None yet.

## Related Code Areas
src/simulation_quality/scorers/world_dynamics.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None in the simulation.

## Problem
The world scorer takes points for "no calamity in 500 ticks" and "no region changed in 1000 ticks", but only inside the branch that handles such an event. So a world with no such event never loses the points, and the first late event is scored as the fault, in place of its own good score. Found by the lead, 2026-12-26; read by rpg-planner on main 1501e70d4, not run.

## Approach
As in Scope.

## Revert Path
Revert the pull request.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
