---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261214-SLEEP-AND-RECOVER-TRY-ONLY-THE-NEAREST-INN-NOT-THE-NEAREST-USABLE-ONE
phase: open
date: 2026-12-14
tags: []
---

# TCK-20261214-SLEEP-AND-RECOVER-TRY-ONLY-THE-NEAREST-INN-NOT-THE-NEAREST-USABLE-ONE

## Title
Sleep and recover try only the nearest inn, so a farther usable inn is never chosen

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
files 4; src 10-40; layers 1

## Request Summary
From owner decision #1093 7685488528 (an external AI review of PR #1123, verified by lead-planner-u24 against the code).
The sleep and recover goals take the nearest inn first, and only then ask whether its bed is a way (`_bed_is_a_way`). If the nearest inn is not a way (no coin, every bed held, past bed reach, outside the home range), no other inn is tried. The body rests where it stands even when a farther inn is a way.
Code at d131b1033 (PR #1123 head):
- `SleepScorer`: src/ai/goals/scorers.py:124-126 (pre-existing).
- `RecoverScorer`: src/ai/goals/scorers.py:307-308 (new in #1123); with no way it rests in place (:311-312).
- `_bed_is_a_way`: src/ai/goals/scorers.py:106-110.
- `SpatialQueryService.nearest_building`: src/engine/spatial_query.py:32-45 returns one building, the nearest by Manhattan distance.

## Scope
1. One helper for both scorers: the inns that are a way for this body (`_bed_is_a_way`), then the nearest of those.
2. `SleepScorer` and `RecoverScorer` use it. With no usable inn, both keep resting where the body stands (`REST_HERE_TARGET_ID`).
3. Re-measure crowded_frontier after it lands.

## Out of Scope
- Where the inn list comes from (true map vs known places): TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES moves these same lines to the known-place readers. Whichever lands second keeps the "usable first, then nearest" order.
- The bed-reach, payment and home-range rules inside `_bed_is_a_way`.
- Ties between inns at the same distance beyond a fixed, deterministic order (building id).

## Acceptance Criteria
- A two-inn test for `SleepScorer`: the near inn is not a way, the far one is a way within bed reach; the goal targets the far inn.
- The same two-inn test for `RecoverScorer`.
- Existing tests still pass: one usable inn, no usable inn (rest here), exactly at bed reach.
- crowded_frontier re-measured after it lands, with the before and after numbers in the PR.
- The PR names its SimQ coverage.

## Related Tickets
- TCK-20261117-RECOVER-SCORER-FALLS-BACK-TO-THE-TOWN-CENTRE-AT-ANY-DISTANCE (the recover scorer change in #1123)
- TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES (same lines; see Out of Scope)
- TCK-20261214-RESTED-ORCS-WIPE-OUT-THE-CROWDED-VILLAGE-IN-DAYLIGHT (the crowded_frontier measure)

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/guidelines/intentional_divergences.md (2.267, 2.268)

## Related Stored Artifacts
None.

## Related Code Areas
- src/ai/goals/scorers.py (`_bed_is_a_way`, `SleepScorer`, `RecoverScorer`)
- src/engine/spatial_query.py (`nearest_building`)
- tests/unit/strategic/test_recover_goes_only_to_a_bed_in_reach.py, tests/mechanic_scenarios/test_sleep_pull_nearest_open_way.py

## Assumptions / Open Questions
- Distance: `nearest_building` uses Manhattan distance; `_bed_is_a_way` uses `_travel_tiles`. The plan picks one and says which.
- Cost: `_bed_is_a_way` runs once per inn instead of once. Inn counts are small; a perf read is a flag only.

## Durable state, lifecycle and clocks
No new durable state. The scorers read state and return a target.

## Problem
A body whose nearest inn is not a way rests in place, even with a usable inn farther away but within bed reach.

## Approach
Filter the inns that are a way, then take the nearest; one helper used by both scorers.

## Revert Path
Revert the one commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
