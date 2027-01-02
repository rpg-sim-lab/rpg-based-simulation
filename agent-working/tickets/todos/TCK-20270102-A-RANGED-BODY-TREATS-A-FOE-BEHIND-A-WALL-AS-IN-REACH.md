---
status: active
layer: combat
authority: P2
audience: agent
ticket_id: TCK-20270102-A-RANGED-BODY-TREATS-A-FOE-BEHIND-A-WALL-AS-IN-REACH
phase: open
date: 2027-01-02
tags: []
---

# TCK-20270102-A-RANGED-BODY-TREATS-A-FOE-BEHIND-A-WALL-AS-IN-REACH

## Title
A ranged body does not treat a foe behind a wall as in reach

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
Reach and a clear line are asked in different places. Attack permission asks both. Two other places ask the distance only (found by reading at bc94f15ffb; nothing was run and how often it happens is not measured):
- The wake for a foe one is not fighting yet fires for a foe within range behind a wall, and its search also covers the body's own tile.
- A chase ends on distance alone. An archer that has its quarry in range behind a wall stops its chase there, does not walk round the wall, and its chase count starts again each time, so the chase is never broken off either. Nothing wakes it when the line becomes clear without a change of distance.

## Scope
1. One question "can I strike it from here" (distance and clear line) used by attack permission, the wake for a foe and the end of a chase.
2. A ranged body with its quarry in range but behind a wall goes on walking until the line is clear, or gives the chase up by the usual count.
3. The own tile is left out of the search.

## Out of Scope
How sight and smell work; melee reach; the cost of a brain turn.

## Acceptance Criteria
- Real kernel, two ranged kinds, a wall between hunter and quarry with a way round: the hunter walks until it can shoot, and shoots. Control: the old order, where it stands.
- A foe behind a wall costs no brain turn of its own in every tick.
- The mirror of the wake rule in the scene of "notice and decide" uses the scheduler's own reach.

## Related Tickets
- TCK-20261215-HELD-PURSUIT-FRESH-EYES-FOLLOW-UPS (its item 4)
- TCK-20270101-A-CHASER-THAT-REACHES-ITS-QUARRY-LOSES-A-TICK-BEFORE-IT-STRIKES

## Related Docs
- docs/mechanics/02_combat_laws.md
- docs/engine/contracts/tactical_contract.md

## Related Stored Artifacts
None.

## Related Code Areas
the candidate selector; the scheduler wakes; the movement dispatch

## Assumptions / Open Questions
- Whether the path finder already leads round a wall to a tile with a clear line, or needs a goal tile chosen for it, is to be checked first.
