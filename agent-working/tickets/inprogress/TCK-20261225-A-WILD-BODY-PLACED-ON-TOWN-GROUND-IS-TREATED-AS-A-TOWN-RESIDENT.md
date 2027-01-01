---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261225-A-WILD-BODY-PLACED-ON-TOWN-GROUND-IS-TREATED-AS-A-TOWN-RESIDENT
phase: inprogress
date: 2026-12-25
tags: []
---

# TCK-20261225-A-WILD-BODY-PLACED-ON-TOWN-GROUND-IS-TREATED-AS-A-TOWN-RESIDENT

## Title
A wild body placed on town ground is treated as a town resident

## Status
INPROGRESS

## Tier
standard

## Type
bug

## Priority
P3

## Route
R2

## Estimate
files 4; src small; layers 1

## Request Summary
A home tile written at placement is not the same as living there. Raised by the independent review of the town-return change.

## Scope
Design question for rpg-designer: what makes a body a resident of a town. One rule for every kind; no town or species exception.

## Out of Scope
No code in this filing.

## Acceptance Criteria
1. A body that keeps no coin and was only placed inside a town region is not scored for the town return, and a resident still is (control).

## Related Tickets
- TCK-20261225-A-HUNGRY-PLANT-EATER-WHERE-A-TOWN-AND-WILD-LAND-OVERLAP-SEARCHES-THE-TOWN-FIRST (the same overlap)
- TCK-20261209-TOWN-RETURN-SCORES-BODIES-THAT-HAVE-NO-USE-FOR-A-TOWN

## Related Docs
docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts


## Related Code Areas
src/ai/goals/scorers.py (_uses_town); world placement

## Assumptions / Open Questions
Read, not run: the town return is scored for a body with no coin whose home_position lies in a settlement region. Placement keeps the placement tile as home (small_plant_eater and wolf species content). Region bounds overlap, and precedence can resolve a wild body's tile to a town.

## Durable state, lifecycle and clocks
To be decided with the design.

## Problem
A wild body placed on town ground is drawn to the town centre.

## Approach
A design answer first where one is named, then one rule for every kind.

## Revert Path
Revert the PR.

## Design answer (rpg-designer, 2027-01-02, read on main, not run)
- A town pulls only a body it can serve: `keeps_coin(body)`. The second way in `_uses_town` ("its home lies in a settlement") goes: a home tile says where a body was put, not what a town gives it. The "held against it" test stays. No new field for residents.
- Check first: a people's child keeps coin by its species like its parents, so it stays drawn to town; and nobody in the shipped worlds came in only by the home clause. If someone did, name the kind and ask rpg-designer.
- Proof: a wolf and a small plant eater placed on town ground get no town return; control: a human there does.
- Not here: a kept animal comes home because of a bond to its owner, not because of a tile.

## Implementation Notes


## Test Summary


## Files Changed


## Completion Summary

