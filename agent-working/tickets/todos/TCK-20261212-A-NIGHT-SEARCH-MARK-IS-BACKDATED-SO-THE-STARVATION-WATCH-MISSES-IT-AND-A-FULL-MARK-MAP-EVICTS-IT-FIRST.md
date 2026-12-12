---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261212-A-NIGHT-SEARCH-MARK-IS-BACKDATED-SO-THE-STARVATION-WATCH-MISSES-IT-AND-A-FULL-MARK-MAP-EVICTS-IT-FIRST
phase: open
date: 2026-12-12
tags: []
---

# TCK-20261212-A-NIGHT-SEARCH-MARK-IS-BACKDATED-SO-THE-STARVATION-WATCH-MISSES-IT-AND-A-FULL-MARK-MAP-EVICTS-IT-FIRST

## Title
A night search mark is backdated, so the starvation watch does not count it and a full mark map evicts it first

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R3

## Estimate
files 6; src 3; layers 2

## Request Summary
Found by the adversarial review of TCK-20261211-A-STARVING-BODY-THAT-KNOWS-NO-FOOD-WIDENS-ITS-SEARCH-AND-MAY-SEARCH-AT-NIGHT (2026-12-12; inspected, not executed). A night mark is stored as `now - (search_cell_forget_ticks - search_night_mark_forget_ticks)`, that is 2100 ticks in the past, to give it a short life.
1. `run_ledger` counts `remembered_swept_cells` with `marked >= streak["since"]`, so a starving body's night marks are not counted until its streak is 2100 ticks old.
2. `with_marks` evicts by stored tick. On a full map of marks all younger than 2100 ticks, each night write evicts the night mark before it, so two near cells can alternate. No eviction of an unexpired mark was counted on the three gate worlds (seed 42, 5000 ticks).

## Scope
A night mark's real write tick is readable (typed, not inferred from the tick), and both readers use it.

## Out of Scope
- The night rule, its settings and the mark's short life.

## Acceptance Criteria
- The watch counts a night mark written inside the streak.
- On a full map a new night mark does not evict the one before it while older marks exist.

## Related Tickets
- TCK-20261211-A-STARVING-BODY-THAT-KNOWS-NO-FOOD-WIDENS-ITS-SEARCH-AND-MAY-SEARCH-AT-NIGHT

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/observability/starvation_watch.md

## Related Stored Artifacts
- None.

## Related Code Areas
- src/engine/search_cells.py, src/observability/run_ledger.py

## Assumptions / Open Questions
- Whether a real body fills 128 marks inside 2100 ticks on a larger world.

## Durable state, lifecycle and clocks
Likely a typed field beside the mark tick.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
