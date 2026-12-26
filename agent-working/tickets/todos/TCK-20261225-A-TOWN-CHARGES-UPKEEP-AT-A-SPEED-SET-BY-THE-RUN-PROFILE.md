---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261225-A-TOWN-CHARGES-UPKEEP-AT-A-SPEED-SET-BY-THE-RUN-PROFILE
phase: open
date: 2026-12-25
tags: [determinism]
---

# TCK-20261225-A-TOWN-CHARGES-UPKEEP-AT-A-SPEED-SET-BY-THE-RUN-PROFILE

## Title
A town charges upkeep at a speed set by the run profile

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
files 6; src <100; layers 2

## Request Summary
The town phase pays debts, meets building upkeep and resets the count of maintenance shifts on every second pass. How often a pass runs is a technical setting of the run profile, so a building must earn its upkeep in 2 ticks in the live server and in 20 in the daily batch. rpg-planner asked for the ticket on 2026-12-25.

## Scope
1. The upkeep period is a time in world data, independent of the profile. rpg-designer, 2026-12-25: 20 ticks everywhere, one value for debts, the count reset and the top-ups alike, so PROD_SMALL's result stays unchanged.

## Out of Scope
- The suppression penalty in the same phase: TCK-20261225-A-SUPPRESSED-REGION-NO-LONGER-WEARS-DOWN-THE-BODIES-IN-IT.
- The heal on town tiles: TCK-20261225-GROUND-IN-A-TOWN-NO-LONGER-HEALS-WHOEVER-STANDS-ON-IT.
- The other rules whose speed hangs on the profile: TCK-20261225-THE-LIVE-SERVER-AND-THE-DAILY-BATCH-RUN-THE-SAME-WORLD-AT-DIFFERENT-RULE-SPEEDS.

## Acceptance Criteria
- Real kernel, two profiles, one seed: a building meets or misses its upkeep on the same ticks, and a debt is paid on the same tick.
- Tested with one town under two profiles: same purses, debts, shift counts and closures at the same tick.
- Under PROD_SMALL the state hash is unchanged.
- The Bible gets a known-limit line: a shift lasts 200 ticks and the count resets every 20, so the cap of shifts per period hardly ever binds.

## Related Tickets
- TCK-20261225-GROUND-IN-A-TOWN-NO-LONGER-HEALS-WHOEVER-STANDS-ON-IT
- TCK-20261225-THE-LIVE-SERVER-AND-THE-DAILY-BATCH-RUN-THE-SAME-WORLD-AT-DIFFERENT-RULE-SPEEDS
- TCK-20261225-A-BUILDINGS-UPKEEP-PERIOD-IS-ONE-DAY (later: the period becomes one day)

## Related Docs
- docs/mechanics/03_economic_laws.md

## Related Stored Artifacts
None yet.

## Related Code Areas
- src/engine/town_resolution.py, src/engine/cadence.py, src/config/profiles.py, src/config/loader.py

## Assumptions / Open Questions
None open.

## Durable state, lifecycle and clocks
No new state expected. The clock is the point of the ticket: world time, not a profile's cadence.

## Problem
On main 1937b1fd5 (read; src/engine/town_resolution.py:79, src/config/profiles.py:112, src/config/loader.py:19): upkeep every 2 ticks for the command line and the live server (cli_default sets no cadence), every 20 for the daily batch, the gates and calibration (PROD_SMALL), every 10 for PROD_DEFAULT and PROD_LARGE, every 4 for PROD_STRESS.

## Approach
Plan first, with a design-fit check if a new world setting is added. Own PR.

## Revert Path
Revert the PR; no stored state changes.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
