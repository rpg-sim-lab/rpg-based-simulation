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
files 12; src 51-150; layers 3

## Request Summary
New gameplay designed by rpg-designer on 2026-12-25. Owner: yes, #1093 8061637941, "yes, but don't hardcode that only, they enter the state like weak or injured". All bodies move at the same speed, so no hunter catches running prey in the open. In 30 staged chases (q637), hunters caught 17 before #1373, 15 of them because the prey was stuck at its region's edge; with #1373 they catch 9, mostly at the edge of the world. Nobody caught a running quarry in the open on either side.

## Scope
- A badly hurt body enters a named state (injured) and leaves it when it heals. Slower movement is one effect of the state. Its start, its end and its effects are values in a data file, provisional, the same for every kind unless a natural trait differs.
- The state lives in an existing record. Proposed: the status effect on the body, which nothing creates today; not the wound, because wounds never heal by an earlier decision. rpg-designer rules on this before the plan.
- The step's time is multiplied by the pace the state declares.
- It goes into the existing step-time rule, in one shared function used by steps, swaps and yields.
- Mechanics Bible movement text says the same.

## Out of Scope
- Other causes (hunger, exhaustion) and other effects of the state.
- A speed per kind or per movement mode; healthy bodies do not change.
- Tuning after the first run.

## Acceptance Criteria
- [ ] Design-fit reply on the plan before code; sent to the lead.
- [ ] The movement code names no health share and no state by name; it asks for the pace of the body's states.
- [ ] A body enters the state once and leaves it once while it heals (no flipping), read from typed events.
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
The state is durable: entered below one health share, left above a higher one or at death, in the checkpoint and visible to the inspector.

## Problem
A wounded animal runs as fast as a healthy one, so wounding prey does not help a hunter.

## Approach
Declare the state in data, enter and leave it in one place, and let the step-time rule read the pace of the states a body holds.

## Revert Path
Revert the PR that lands it.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
