---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261225-A-BADLY-HURT-BODY-MOVES-SLOWER-UNTIL-IT-HEALS
phase: inprogress
date: 2026-12-25
tags: []
---

# TCK-20261225-A-BADLY-HURT-BODY-MOVES-SLOWER-UNTIL-IT-HEALS

## Title
A badly hurt body walks and runs slower until it heals

## Status
INPROGRESS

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
- Weighing flight by the slower pace: TCK-20261225-A-SLOWED-BODY-WEIGHS-FLIGHT-AS-IF-IT-COULD-STILL-RUN (known gap, named in the PR body).
- Other causes (hunger, exhaustion) and other effects of the state.
- A speed per kind or per movement mode; healthy bodies do not change.
- Tuning after the first run.

## Acceptance Criteria
- [ ] Design-fit reply on the plan before code; sent to the lead.
- [ ] The movement code names no health share and no state by name; it asks for the pace of the body's states.
- [ ] A body enters the state once and leaves it once while it heals (no flipping), read from typed events.
- [ ] Real kernel, in the open far from any edge: prey at FULL health, awake, takes one blow, becomes injured, flees and is caught. Wolf and human, each on a small plant eater. Control: the state declared without a movement effect; the prey gets away.
- [ ] An injured hunter falls behind a healthy quarry.
- [ ] Health moving between 70% and 80% does not flip the state; at 80% it ends and the pace is normal.
- [ ] A body never injured travels in exactly as many ticks as before.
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
- 2026-12-25, RULING (rpg-designer; replaces the health steps and the straight line of earlier today):
  - The state is a status effect of kind "injured", one state with one pace. Entered below 70% health, left at 80% or above; pace 1.4 (a step takes 1.4 times as long). All provisional, in data. Not half: one wolf bite leaves a small plant eater at 55%, one human blow at 65% (by formula), and one blow then an escape is how 24 of 59 wolf hunts and 114 of 180 human hunts failed (24 daily runs, d1641d699).
  - Movement asks what pace the body's states give; it never looks for the name or at health. With two slowing states the slowest counts; they do not multiply.
  - One place decides entering and leaving: where a health change is committed (blows, healing, rest, level-up, a change of maximum health). A body that starts the world hurt enters it at the start.
  - Held at most once; ended by its health rule only, never by an expiry tick.
  - The places that read "frozen" and "stunned" by name stay as they are.
  - Shown wherever a body's condition is shown.
  - "Weak" (hunger, tiredness) is named for later and not built. Design-fit checks on paper that it could be added as data plus its own start rule, with no change to movement.
  - If the catching test fails, the distance per tick goes to rpg-designer before a number changes.

## Test Summary

## Files Changed

## Completion Summary
