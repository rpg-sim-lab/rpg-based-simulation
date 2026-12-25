---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261225-THE-SCHEDULER-MEASURES-LEVEL-OF-DETAIL-FROM-THE-ORIGIN-IN-A-WORLD-WITH-NO-TOWN
phase: open
date: 2026-12-25
tags: []
---

# TCK-20261225-THE-SCHEDULER-MEASURES-LEVEL-OF-DETAIL-FROM-THE-ORIGIN-IN-A-WORLD-WITH-NO-TOWN

## Title
The scheduler measures level of detail from the origin in a world with no town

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
files 4; src 1-150; layers 1

## Request Summary
`src/engine/scheduler.py` takes `state.town_center` as its level-of-detail focus point and falls back to `(0.0, 0.0)` when the world has no town, so bodies near the map's corner are treated as the ones in view.

## Scope
Decide what a town-less world's focus is (none, or a declared one) and make the scheduler use it.

## Out of Scope
- The town goals (done in TCK-20261109-STATE-TOWN-CENTER-DEFAULT-IS-A-SENTINEL-A-RETREAT-CAN-AIM-AT).

## Acceptance Criteria
- [ ] In a world with no town, no body's update cadence depends on its distance from the origin.

## Related Tickets
- TCK-20261109-STATE-TOWN-CENTER-DEFAULT-IS-A-SENTINEL-A-RETREAT-CAN-AIM-AT

## Related Docs
- docs/mechanics/06_worldbuilding_foundation.md

## Related Stored Artifacts
- None.

## Related Code Areas
- src/engine/scheduler.py

## Assumptions / Open Questions
- How much the origin focus changes a run is not measured.

## Durable state, lifecycle and clocks
None expected.

## Problem
The origin stands in for a focus point that does not exist.

## Approach
Not designed yet.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
