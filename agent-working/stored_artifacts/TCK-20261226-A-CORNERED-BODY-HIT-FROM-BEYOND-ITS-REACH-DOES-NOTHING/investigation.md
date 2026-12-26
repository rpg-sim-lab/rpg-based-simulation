---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20261226-A-CORNERED-BODY-HIT-FROM-BEYOND-ITS-REACH-DOES-NOTHING
artifact_type: investigation
tags: [combat, cognition]
---

# Investigation

All findings are inspected (source read on 19770e06f); nothing was run.

## The older cornered-hold ticket
TCK-20261116-A-CORNERED-HOLD-ENDS-ON-A-LIVE-ACTION-TASK-AND-WALKS-BACK-INTO-THE-FIGHT (still in todos) is about a typed `AVOID_NO_ROUTE` hold ending on a live action task. `AVOID_NO_ROUTE` has no hit under `src/`, so that mechanism appears gone with the scored brain. It does not answer this ticket. Whether it can be closed is for rpg-planner. TCK-20261021-FLIGHT-OSCILLATION-... (b) is marked as closing with the scored brain.

## Cause
`_answers`: with chance to get away 0 and `_cornered_by` false, the bids are recomputed at danger 0. Flight bids 0, keeping away is not offered against an engaged threat, and the strike keeps only motive and grudge.

## What the chosen strike does at range
The tactical pass carries it out, and two existing reflexes can stop it from closing in:
- `HOLD_CHOKEPOINT`: a VANGUARD with no group, standing in a gap between two blocked tiles, within 5 tiles and out of its reach, holds.
- `SEEK_COVER`: a skirmisher, or a body under 40% health (more with scars) or wound-distressed, facing a threat of range above 2, moves to a tile out of its sight. The ticket says the brain has no cover option; this is a reflex in how the strike is carried out, not a bid.
Neither is changed here. The scenario's bodies are above 40% health with no wounds and stand in no gap, except in the walled row, where holding is the wanted result.

## Back and forth at the world's edge (predicted)
One step toward the archer gives a flight point again, and an equal body with a way out flees. Counted hits lower the chance only after a held flight. The at-most-two assertion may therefore fail; the printed rows then go to rpg-designer through rpg-planner.

## Ordering
The ticket says it starts after the companions change is on main. That change was not identified in the log of origin/main, so this was not confirmed.
