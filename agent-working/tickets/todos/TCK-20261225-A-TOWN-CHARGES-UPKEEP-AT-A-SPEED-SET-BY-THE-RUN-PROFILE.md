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
1. The upkeep period is a time in world data, independent of the profile. PROD_SMALL's result stays unchanged (20 ticks) unless rpg-designer picks another number (asked 2026-12-25).
2. The suppression penalty in the same phase adds up from pass to pass and is not taken back (see Implementation Notes). No world switches it on, so it is latent: rpg-designer rules whether it becomes a plain factor while suppressed, or goes.

## Out of Scope
- The heal on town tiles: TCK-20261225-GROUND-IN-A-TOWN-NO-LONGER-HEALS-WHOEVER-STANDS-ON-IT.
- The other rules whose speed hangs on the profile: TCK-20261225-THE-LIVE-SERVER-AND-THE-DAILY-BATCH-RUN-THE-SAME-WORLD-AT-DIFFERENT-RULE-SPEEDS.

## Acceptance Criteria
- Real kernel, two profiles, one seed: a building meets or misses its upkeep on the same ticks, and a debt is paid on the same tick.
- Under PROD_SMALL the state hash is unchanged, unless the period was changed on purpose.

## Related Tickets
- TCK-20261225-GROUND-IN-A-TOWN-NO-LONGER-HEALS-WHOEVER-STANDS-ON-IT
- TCK-20261225-THE-LIVE-SERVER-AND-THE-DAILY-BATCH-RUN-THE-SAME-WORLD-AT-DIFFERENT-RULE-SPEEDS

## Related Docs
- docs/mechanics/03_economic_laws.md

## Related Stored Artifacts
None yet.

## Related Code Areas
- src/engine/town_resolution.py, src/engine/cadence.py, src/config/profiles.py, src/config/loader.py

## Assumptions / Open Questions
- The upkeep period as a time in the world, and the suppression ruling (rpg-designer).

## Durable state, lifecycle and clocks
No new state expected. The clock is the point of the ticket: world time, not a profile's cadence.

## Problem
On main 1937b1fd5 (read; src/engine/town_resolution.py:79, src/config/profiles.py:112, src/config/loader.py:19): upkeep every 2 ticks for the command line and the live server (cli_default sets no cadence), every 20 for the daily batch, the gates and calibration (PROD_SMALL), every 10 for PROD_DEFAULT and PROD_LARGE, every 4 for PROD_STRESS.

## Approach
Plan first, with a design-fit check if a new world setting is added. Own PR.

## Revert Path
Revert the PR; no stored state changes.

## Implementation Notes
Executed by rpg-implementer-ubuntu-3 on 1937b1fd5 (real kernel).

Suppression, staged on for a body that is not of the owner's faction (same runs): attack 12, 10, 8, 7, 6, 5, 4, one step per pass, reached at tick 11 (every tick) or 101 (every 10); speed 10 to 9 once; defence unchanged. It is written to the stored values. Read, not run: a stat recompute (level-up, gear, wound) resets it and it starts again. Nothing in src, tools, data or config switches suppression on; only tests do.

## Test Summary

## Files Changed

## Completion Summary
