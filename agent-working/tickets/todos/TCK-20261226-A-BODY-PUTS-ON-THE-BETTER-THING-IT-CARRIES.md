---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261226-A-BODY-PUTS-ON-THE-BETTER-THING-IT-CARRIES
phase: open
date: 2026-12-26
tags: [cognition]
---

# TCK-20261226-A-BODY-PUTS-ON-THE-BETTER-THING-IT-CARRIES

## Title
A body puts on the better thing it carries

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 7; src M; layers 2

## Request Summary
Worn gear changes attack, defence and health, but nothing ever starts wearing: the function that picks a better item has no caller, no goal or action exists, and the change does not check that the body owns the item. Owner decision #1093 8086210617 (2026-12-26): no ambition ships until a body has three really different ways to pursue it. Design: rpg-designer's page "Three ways per aim" (2026-12-26), kept in this ticket's Scope as far as it binds. Code facts were read on b62a4b05f, nothing run.

## Scope
1. A scored goal: how much better the best item in the bag is than the worn one, times the larger of bravery and safety. It bids inside 20 to 45.
2. A short act that costs a moment. The old piece goes back into the bag; nothing appears or vanishes.
3. The best item, not the last better one found; ownership is checked where the change is applied.
4. Who: a body that can wear or hold gear, by property. Is the starting kit of placed bodies worn? Count it; if not, this goal puts it on.

## Out of Scope
Buying gear. Looting rules. Item values. Making the errand step (TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF) or copying it. Ambitions and plans. Anything elaborate on experience or levels: the owner reworks the levelling system soon.

## Acceptance Criteria
- [ ] Real kernel, default flags, two kinds or more: a body with a better weapon in its bag wears it and hits harder; a body with a worse one does not change; in a fight it does not change clothes.
- [ ] Item count before and after is equal.
- [ ] A change for an item the body does not hold is refused.

## Related Tickets
- TCK-20261202-NO-GATE-WORLD-BODY-CARRIES-A-WEAPON-OR-ARMOUR-SO-WEAR-AND-REPAIR-ARE-UNEXERCISED (gives bodies something to wear)

## Related Docs
- docs/plans/systemic_world/cognition_milestone_design.md

## Related Stored Artifacts
None yet.

## Related Code Areas
src/core/equipment.py, src/ai/goals/, src/engine/patches.py

## Assumptions / Open Questions
Values are first values in data; no tuning run.

## Durable state, lifecycle and clocks
See Scope; the plan names every new record.

## Problem
Worn gear changes attack, defence and health, but nothing ever starts wearing: the function that picks a better item has no caller, no goal or action exists, and the change does not check that the body owns the item.

## Approach
As in Scope; the plan decides the code.

## Revert Path
Revert the pull request; no migration.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
