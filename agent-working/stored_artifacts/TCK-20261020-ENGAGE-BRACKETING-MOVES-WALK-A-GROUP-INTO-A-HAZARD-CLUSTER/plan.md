---
status: historical
layer: strategy
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261020-ENGAGE-BRACKETING-MOVES-WALK-A-GROUP-INTO-A-HAZARD-CLUSTER
date: 2027-01-01
tags: []
---

# Plan: a body does not step onto worse land for a better fighting place

Step 3 of the plan of TCK-20261227-A-BODY-LEAVES-LAND-THAT-HURTS-IT (read there by the design review). Rule direction: rpg-designer, 2026-10-31, in the ticket: no exemption for a fight.

Known by reading (src/engine/tactical.py, src/engine/positioning.py): a bracketing place, a point to intercept at, a place of cover and the group's gathering point are picked with no look at the land. The goal of the fight as a whole already pays for the land at the enemy (`price_land`); only the extra step to a better place does not. A level 2 land now takes the whole health in about 600 ticks, no longer 20 HP a tick, so the step is no death trap any more, but it is a loss for nothing.

## Rule
A body does not take up a place it does not need on land that takes more health from it than the land it stands on. It then does the next thing it would do anyway (strike, close in, hold). Measured with `hazard_rate` of the two regions for this body (one small helper beside the code in `rest_tile.py` or `land_cost.py` that already reads it; no second reading of the rate).
- It covers: BRACKETING, INTERCEPTING (then it heads for the enemy itself), SEEK_COVER, REGROUP.
- It does not cover: going at the enemy itself (the goal paid for it), guarding an ally (the ally stands there), a flight.
- A body that endures the land (rate 0) takes the place as before: the rule is the body's own, no kind is named.

## Steps
1. A real-kernel scene with a control shows the fault: a body brackets onto harmful land. If it does not show, the ticket is closed with that evidence.
2. The rule in the four places of `tactical.py`, with unit rows for each.
3. Docs (planner): ch04 "The Price Of Land", divergence 2.373.

## Left out
The ticket's second finding (a group fights on after its leader left): looked at by the planner, own ticket if it still holds. A way around harmful land for the walk itself. Counts over whole worlds: a level 2 land now takes the whole health in about 600 ticks, the eight-tick deaths of the ticket cannot happen any more.
