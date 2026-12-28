---
status: active
layer: economy
authority: P1
audience: agent
ticket_id: TCK-20261226-REPAIR-CRAFT-AND-PAID-NEWS-SPEND-COIN-KEPT-FOR-MEALS-AND-A-BED
phase: open
date: 2026-12-26
tags: []
---

# TCK-20261226-REPAIR-CRAFT-AND-PAID-NEWS-SPEND-COIN-KEPT-FOR-MEALS-AND-A-BED

## Title
Repair, crafting and paid news spend coin a body keeps for its meals and bed

## Status
OPEN

## Tier
standard

## Type
repair

## Priority
P2

## Route
R2

## Estimate
files 5; src 1-150; layers 2

## Request Summary
Quests PR 2 brings one shared number for the coin a body keeps (coin_reserve). Only the quest bid reads it. Repair, crafting and paid information still spend down to nothing.

## Scope
- Repair, crafting and paid information count only the coin above the reserve.
- Meals and beds may spend the reserve: it is kept for them.

## Out of Scope
- Gear buying and lessons: their own PRs read the reserve.
- The size of the reserve.

## Acceptance Criteria
- [ ] A body with exactly the reserve does not pay for a repair, a craft or news; with the price on top it does (control).
- [ ] The same body still buys its meal and its bed.
- [ ] Two kinds of body are covered, in a scenario through the kernel.

## Related Tickets
- TCK-20261208-BODIES-PURSUE-THE-QUESTS-THEY-HOLD (brings coin_reserve; must be on main first)
- TCK-20261226-A-WISH-FOR-BETTER-GEAR-RAISES-HOW-MUCH-A-BODY-WANTS-COIN

## Related Docs
- docs/mechanics/03_economic_laws.md

## Related Stored Artifacts
None yet.

## Related Code Areas
- src/engine/coin_reserve.py (from quests PR 2), the repair, blacksmith and paid information services

## Assumptions / Open Questions
The spending places come from rpg-implementer's list of 2026-12-26 (code read, nothing run). How often a body spends its meal money this way is not measured.

## Durable state, lifecycle and clocks
No new record or field: one more reader of an existing number.

## Problem
A body can pay for a repair with the coin for its next meal.

## Approach
Read the shared reserve at the choice, not at the payment, so the body does not walk there for nothing.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
