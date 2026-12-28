---
status: active
layer: economy
authority: P2
audience: agent
ticket_id: TCK-20261226-A-WISH-FOR-BETTER-GEAR-RAISES-HOW-MUCH-A-BODY-WANTS-COIN
phase: open
date: 2026-12-26
tags: [cognition]
---

# TCK-20261226-A-WISH-FOR-BETTER-GEAR-RAISES-HOW-MUCH-A-BODY-WANTS-COIN

## Title
A wish for better gear raises how much a body wants coin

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
files 4; src S; layers 2

## Request Summary
A body that cannot afford the better gear it wants keeps its coin, and nothing in it works toward the price. The buying ticket names this ("the price feeds coin wanted"); it is split off so that ticket stays one behaviour. Owner decision #1093 8086210617.

## Scope
1. The reserve given to `coin_wanted` becomes the meal reserve plus the base price of the cheapest item that beats what the body wears or carries. The function that finds that item is the buying ticket's.
2. Quests taken for coin, and selling once it exists, read that one reserve.

## Out of Scope
A stored price or any new durable field: the wish is worked out from what the body has and common price knowledge. Price formulas. Ambitions.

## Acceptance Criteria
- [ ] Real kernel, default flags, two kinds or more: a body with worse gear and too little coin takes a paid quest that the control, already wearing the better piece, leaves.
- [ ] A body that lacks a meal's coin still buys food first.

## Related Tickets
- TCK-20261226-SHOPS-CARRY-GEAR-AND-BODIES-BUY-BETTER-GEAR
- TCK-20261208-BODIES-PURSUE-THE-QUESTS-THEY-HOLD
- TCK-20261123-A-BODY-KEEPS-ITS-FOOD-AND-SELLS-ONLY-FOR-A-PURPOSE-IT-HAS-FOR-THE-COIN

## Related Docs
- docs/plans/systemic_world/cognition_milestone_design.md

## Related Stored Artifacts
None yet.

## Related Code Areas
src/economy/coin_want.py, src/town/quest_offer.py

## Assumptions / Open Questions
Starts after the buying ticket and the quest pursuit ticket are on main.

## Durable state, lifecycle and clocks
None new.

## Problem
Wanting something costly does not make a body earn.

## Approach
As in Scope.

## Revert Path
Revert the pull request; no migration.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
