---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261226-A-CURIOUS-BODY-SEARCHES-THE-UNKNOWN
phase: open
date: 2026-12-26
tags: [cognition]
---

# TCK-20261226-A-CURIOUS-BODY-SEARCHES-THE-UNKNOWN

## Title
A curious body searches the unknown

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 6; src M; layers 2

## Request Summary
The walk over unseen cells exists, but only a hungry body starts it, and the step is written for food. Owner decision #1093 8086210617 (2026-12-26): no ambition ships until a body has three really different ways to pursue it. Design: rpg-designer's page "Three ways per aim" (2026-12-26), kept in this ticket's Scope as far as it binds. Code facts were read on b62a4b05f, nothing run.

## Scope
1. One option of the curiosity scorer (built with visiting a known place): the direction in which the body knows least; bravery raises it.
2. It calls the existing cell walk with its own opening test and its own end: a new place found, or half a day used up. The hunger step is not changed.
3. Who: any body with a curiosity drive above none.

## Out of Scope
Area search for materials. Telling others what was found. Making the errand step (TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF) or copying it. Ambitions and plans. Anything elaborate on experience or levels: the owner reworks the levelling system soon.

## Acceptance Criteria
- [ ] Real kernel, default flags, two kinds or more: a curious, fed body finds a place it did not know and stops; the control without the drive does not set out; hunger or danger ends the walk.

## Related Tickets
- TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF

## Related Docs
- docs/plans/systemic_world/cognition_milestone_design.md

## Related Stored Artifacts
None yet.

## Related Code Areas
src/engine/search_cells.py, src/ai/goals/live_record_route.py

## Assumptions / Open Questions
Values are first values in data; no tuning run.

Limit (planner, 2026-12-26): a homed body searches only inside its leash, so a village body may soon be searched out.

## Durable state, lifecycle and clocks
See Scope; the plan names every new record.

## Problem
The walk over unseen cells exists, but only a hungry body starts it, and the step is written for food.

## Approach
As in Scope; the plan decides the code.

## Revert Path
Revert the pull request; no migration.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
