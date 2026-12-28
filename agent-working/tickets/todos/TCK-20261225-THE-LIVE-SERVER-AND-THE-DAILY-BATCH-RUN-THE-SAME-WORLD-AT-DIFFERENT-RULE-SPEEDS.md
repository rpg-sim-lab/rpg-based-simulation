---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261225-THE-LIVE-SERVER-AND-THE-DAILY-BATCH-RUN-THE-SAME-WORLD-AT-DIFFERENT-RULE-SPEEDS
phase: open
date: 2026-12-25
tags: [determinism]
---

# TCK-20261225-THE-LIVE-SERVER-AND-THE-DAILY-BATCH-RUN-THE-SAME-WORLD-AT-DIFFERENT-RULE-SPEEDS

## Title
The live server and the daily batch run the same world at different rule speeds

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
files 6; src <150; layers 2

## Request Summary
Found by rpg-implementer-ubuntu-3 while tracing TCK-20261225-A-TOWN-CHARGES-UPKEEP-AT-A-SPEED-SET-BY-THE-RUN-PROFILE (read on main 1937b1fd5). How often three groups of world rules run is a field of the run profile. The profiles were made for host sizes, so a world plays differently in the live server than in the runs that are measured.

## Scope
1. Decided by rpg-planner, 2026-12-25: one set of rule speeds for every run, the batch's values, so that no baseline moves; a profile keeps only host limits (memory, workers, queue sizes). The law (rpg-designer): a run profile may decide how often something is computed, never how much happens per day in the world.
2. World dynamics (calamity, resource ecology, threat evolution, camps, births and deaths by population, seasonal pressure, creature territory, displacement, raids): say for each service whether it scales with the time since its last run. Those that do not play at another speed today.
3. The strategic pass (when a body decides again): the same value in the live server and in the measured runs.
4. The governor's policy has its own strategic cadence per runtime mode, read by the scheduler, so a slow host changes which brains are scheduled. Say whether that stays as documented load shedding (docs/engine/architecture.md) and that such a run is not evidence; no change here.

## Out of Scope
- The town phase: TCK-20261225-A-TOWN-CHARGES-UPKEEP-AT-A-SPEED-SET-BY-THE-RUN-PROFILE and TCK-20261225-GROUND-IN-A-TOWN-NO-LONGER-HEALS-WHOEVER-STANDS-ON-IT, which come first.
- Speed of the engine.

## Acceptance Criteria
- One seed and world, the live server's profile and the batch's profile, both without load shedding: the same state hash after 200 ticks, or each remaining difference named with its reason.
- A test fails when a profile sets its own speed for a world rule.

## Related Tickets
- TCK-20261225-A-TOWN-CHARGES-UPKEEP-AT-A-SPEED-SET-BY-THE-RUN-PROFILE

## Related Docs
- docs/engine/architecture.md (law of progressive degradation), docs/engine/performance_contract.md

## Related Stored Artifacts
None yet.

## Related Code Areas
- src/engine/cadence.py, src/config/profiles.py, src/config/loader.py, src/engine/policy.py, src/engine/scheduler.py

## Assumptions / Open Questions
- Does world_dynamics add a fixed amount per pass anywhere? The plan answers it (scope 2).

## Durable state, lifecycle and clocks
No new state expected; the clocks of existing rules get one home.

## Problem
Read on main 1937b1fd5 (src/config/profiles.py:112, src/config/loader.py:19):

| run | world dynamics every | strategic pass every | town pass every |
|---|---|---|---|
| live server and command line (no cadence set, so the defaults) | 50 ticks | 10 | 1 |
| daily batch, gates, calibration (PROD_SMALL) | 100 | 20 | 10 |
| PROD_DEFAULT, PROD_LARGE | 50 | 10 | 5 |
| PROD_STRESS | 20 | 5 | 2 |

Not affected: births, risings, lair spawns, biological needs, lifecycle, building sabotage, concern evaluation (the same in every profile).

## Approach
Plan first, after TCK-20261225-A-TOWN-CHARGES-UPKEEP-AT-A-SPEED-SET-BY-THE-RUN-PROFILE and after #1394. The merge ask tells the owner that the live view slows down to what is measured.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
