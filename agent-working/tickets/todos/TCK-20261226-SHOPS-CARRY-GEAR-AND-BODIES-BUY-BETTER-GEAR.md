---
status: active
layer: economy
authority: P1
audience: agent
ticket_id: TCK-20261226-SHOPS-CARRY-GEAR-AND-BODIES-BUY-BETTER-GEAR
phase: open
date: 2026-12-26
tags: [cognition]
---

# TCK-20261226-SHOPS-CARRY-GEAR-AND-BODIES-BUY-BETTER-GEAR

## Title
Shops carry gear, and a body buys better gear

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
files 9; src M; layers 3

## Request Summary
Shops stock rations, wood and iron ore only. No goal buys anything but food, and the shop is taken as the first one in the list, not the one the body knows. In today's data a shop's purse only falls. Owner decision #1093 8086210617 (2026-12-26): no ambition ships until a body has three really different ways to pursue it. Design: rpg-designer's page "Three ways per aim" (2026-12-26), kept in this ticket's Scope as far as it binds. Code facts were read on b62a4b05f, nothing run.

## Scope
1. The gear goal of the wear ticket gets a second option: a known shop of the right sort. The body sees the stock on arrival; no memory of stock.
2. Shops in start data carry a few weapons and pieces of armour at data prices; what bodies sell to a shop is in its stock.
3. Too dear or not there: the errand ends and that shop is left alone for a day. (The price feeding "coin wanted" moved to TCK-20261226-A-WISH-FOR-BETTER-GEAR-RAISES-HOW-MUCH-A-BODY-WANTS-COIN.)
4. The buy goes to the shop the body stands at.

## Out of Scope
Refilling purses by rule: only sales fill them. Price formulas. Making the errand step (TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF) or copying it. Ambitions and plans. Anything elaborate on experience or levels: the owner reworks the levelling system soon.

## Acceptance Criteria
- [ ] Real kernel, default flags, two kinds or more: a body with coin and a known shop buys and wears the better piece; without enough coin it keeps its coin; the control that knows no shop does not walk.
- [ ] Coin and items are conserved.

## Related Tickets
- TCK-20261226-A-WISH-FOR-BETTER-GEAR-RAISES-HOW-MUCH-A-BODY-WANTS-COIN (the price wish, split off)
- TCK-20261225-A-BODY-WITH-GOODS-IT-DOES-NOT-NEED-HAS-NO-GOAL-TO-SELL-OR-STORE-THEM
- TCK-20261007-SHOP-AND-BLACKSMITH-TOWN-PATHS-NEVER-RAN-IN-A-COMPILED-WORLD

## Related Docs
- docs/plans/systemic_world/cognition_milestone_design.md

## Related Stored Artifacts
None yet.

## Related Code Areas
src/town/shop.py, data/content/

## Assumptions / Open Questions
Values are first values in data; no tuning run.

## Durable state, lifecycle and clocks
See Scope; the plan names every new record.

## Problem
Shops stock rations, wood and iron ore only. No goal buys anything but food, and the shop is taken as the first one in the list, not the one the body knows. In today's data a shop's purse only falls.

## Approach
As in Scope; the plan decides the code.

## Revert Path
Revert the pull request; no migration.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
