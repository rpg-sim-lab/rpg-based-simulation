---
status: active
layer: economy
authority: P1
audience: agent
ticket_id: TCK-20261225-A-BUILDINGS-UPKEEP-PERIOD-IS-ONE-DAY
phase: open
date: 2026-12-25
tags: []
---

# TCK-20261225-A-BUILDINGS-UPKEEP-PERIOD-IS-ONE-DAY

## Title
A building's upkeep period is one day

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P3

## Route
R3

## Estimate
files 4; src <40; layers 1

## Request Summary
rpg-designer, 2026-12-25: the upkeep period of a building becomes one day (2,400 ticks) instead of 20 ticks, once selling and gathering work. Counts first, then the ruling on the numbers. rpg-planner asked for the ticket.

## Scope
1. Count in the daily batch's worlds: the share of wages that comes from upkeep against business shifts, the shifts per building and day, and what the treasuries spend on top-ups.
2. The counts go to rpg-designer, who rules on the period, the shifts needed and the amounts.
3. Then change the one data value that TCK-20261225-A-TOWN-CHARGES-UPKEEP-AT-A-SPEED-SET-BY-THE-RUN-PROFILE introduces, and the amounts he names.

## Out of Scope
- The home of the value: TCK-20261225-A-TOWN-CHARGES-UPKEEP-AT-A-SPEED-SET-BY-THE-RUN-PROFILE.
- Prices and wages.

## Acceptance Criteria
- The counts are written here with world, seed and ticks.
- After the change the cap of shifts per period binds in a real-kernel run with a control.

## Related Tickets
- TCK-20261225-A-TOWN-CHARGES-UPKEEP-AT-A-SPEED-SET-BY-THE-RUN-PROFILE (first)
- TCK-20261007-SHOP-AND-BLACKSMITH-TOWN-PATHS-NEVER-RAN-IN-A-COMPILED-WORLD

## Related Docs
- docs/mechanics/03_economic_laws.md

## Related Stored Artifacts
None yet.

## Related Code Areas
- src/engine/town_resolution.py, src/engine/work_shift.py

## Assumptions / Open Questions
- Waits for the goods sale goal and the gathering fix.

## Durable state, lifecycle and clocks
The existing count of maintenance shifts, reset once a day instead of every 20 ticks.

## Problem
A shift lasts 200 ticks and the count of shifts resets every 20 (main 1937b1fd5, src/engine/town_resolution.py:79), so the cap of shifts per period hardly ever binds (read, not run).

## Approach
Count, ruling, one data edit.

## Revert Path
Restore the value.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
