---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261225-A-BADLY-HURT-BODY-MOVES-SLOWER-UNTIL-IT-HEALS
phase: open
date: 2026-12-25
tags: []
---

# TCK-20261225-A-BADLY-HURT-BODY-MOVES-SLOWER-UNTIL-IT-HEALS

## Title
A badly hurt body walks and runs slower until it heals

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 6; src <50; layers 2

## Request Summary
New gameplay designed by rpg-designer on 2026-12-25. WAITS for the owner's yes, asked through lead-planner-u24. All bodies move at the same speed, so no hunter catches running prey in the open. In 30 staged chases (q637), hunters caught 17 before #1373, 15 of them because the prey was stuck at its region's edge; with #1373 they catch 9, mostly at the edge of the world. Nobody caught a running quarry in the open on either side.

## Scope
- The time a step takes is multiplied by a pace that depends on the body's current share of health. Provisional values in a data file: half or more 1.0; below half 1.25; below a quarter 1.5.
- It goes into the existing step-time rule, in one shared function used by steps, swaps and yields.
- It reads current health, not the wound record. No new stored field.
- Mechanics Bible movement text says the same.

## Out of Scope
- A speed per kind or per movement mode; healthy bodies do not change.
- Tuning after the first run.

## Acceptance Criteria
- [ ] The owner's yes is recorded here by comment id before any code.
- [ ] Real kernel, open ground, at least two hunter and prey pairs, one of them a wolf and a small plant eater: a hurt quarry is caught by a healthy hunter; a healthy quarry is not (control).
- [ ] A hurt hunter falls behind its prey.
- [ ] A healthy body's journey takes the same ticks as before.
- [ ] The 30 chases of q637 are run once more and the counts are in the PR body.
- [ ] The PR body says that hurt townspeople escape less often.

## Related Tickets
- TCK-20261225-A-BODY-PINNED-AT-ITS-REGIONS-EDGE-COUNTS-AS-CORNERED-THOUGH-OPEN-LAND-LIES-BEYOND (#1373), which lands first
- TCK-20261225-A-SINGLE-ENEMY-KILLS-A-WHOLE-TOWN-ONE-PERSON-AT-A-TIME

## Related Docs
- docs/mechanics/ (movement and terrain cost)

## Related Stored Artifacts
None.

## Related Code Areas
- src/engine/movement.py
- src/engine/pipeline_phases/movement.py

## Assumptions / Open Questions
- TCK-20261114-REROUTE-RUNG (ubuntu) edits the same movement files; whoever merges second rechecks.

## Durable state, lifecycle and clocks
None new; it reads current health.

## Problem
A wounded animal runs as fast as a healthy one, so wounding prey does not help a hunter.

## Approach
Multiply the terrain time of a step by the pace for the mover's health band.

## Revert Path
Revert the PR that lands it.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
