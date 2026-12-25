---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261225-A-GOAL-ENDED-OUTSIDE-THE-GOAL-PASS-LEAVES-ITS-BODY-WITH-NO-GOAL-UNTIL-THE-NEXT-PASS
phase: open
date: 2026-12-25
tags: [strategy]
---

# TCK-20261225-A-GOAL-ENDED-OUTSIDE-THE-GOAL-PASS-LEAVES-ITS-BODY-WITH-NO-GOAL-UNTIL-THE-NEXT-PASS

## Title
A goal ended outside the goal pass leaves its body with no goal until its next goal pass

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 5; src 1-150; layers 1

## Request Summary
TCK-20261223-A-FINISHED-GOAL-LEAVES-ITS-BODY-WITH-NO-GOAL-UNTIL-ITS-NEXT-GOAL-PASS covers endings by the goal pass only. These writers end the current project elsewhere in the tick and nothing chooses until the body's next goal pass (read, not run).

## Scope
In this order:
1. Sleep completion, `src/engine/pipeline_phases/actions.py` (the rest action that finds the body rested): a rested body stands without a goal.
2. Way closed: `src/engine/building_arrival.py`, `src/engine/tactical_objective.py`, `src/engine/lodging.py` (two sites).
3. Guild visit and join: `src/engine/pipeline_phases/guild_visit.py`, `guild_join.py`.

## Out of Scope
Endings by the goal pass, which are done.

## Acceptance Criteria
- [ ] For each writer above, the body has a next goal within one tick or a recorded reason why it waits.

## Related Tickets
- TCK-20261223-A-FINISHED-GOAL-LEAVES-ITS-BODY-WITH-NO-GOAL-UNTIL-ITS-NEXT-GOAL-PASS

## Related Docs
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts

## Related Code Areas
- src/engine/pipeline_phases/actions.py

## Assumptions / Open Questions
- Whether each should choose in the same tick or wake a pass on the next one is open: these writers run after the goal pass.

## Durable state, lifecycle and clocks
None wanted.

## Problem
A rested or turned-away body holds no goal for up to a goal cadence.

## Approach
To plan.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
