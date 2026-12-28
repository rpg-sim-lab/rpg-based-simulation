---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261225-A-BODY-WITH-GOODS-IT-DOES-NOT-NEED-HAS-NO-GOAL-TO-SELL-OR-STORE-THEM
phase: open
date: 2026-12-25
tags: [cognition, economy]
---

# TCK-20261225-A-BODY-WITH-GOODS-IT-DOES-NOT-NEED-HAS-NO-GOAL-TO-SELL-OR-STORE-THEM

## Title
A body with goods it does not need has no goal to sell or store them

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
files 8; src M; layers 2

## Request Summary
Filed by rpg-planner on 2026-12-25 on rpg-designer's word. Read by rpg-implementer, not run: a fed, rested, healthy body whose bag is under half full has no goal that takes it to a buyer or a store. TOWN_RETURN needs about half the slots used and walks to the town centre, where nothing sells. The only walk that ends in a sale is the hungry body's sell step, to a known shop. No walk to store goods exists. The town fallback, which walked any carrier to the nearest town tile, is being retired for every kind (TCK-20261225-A-BODY-WITH-GOODS-AND-NO-GOAL-IS-WALKED-TO-THE-NEAREST-TOWN); it hid this gap.

## Scope
DESIGN FIRST: rpg-designer writes it, with the ambitions work. No code before that. Its bounds:
1. A scored goal, never a fallback.
2. The target is a buyer or a home store the body KNOWS; never a true-map read, never the town centre.
3. The pull comes from the goods (their worth to the body, how full the bag is) and from what the body wants the coin for.
4. It ends when the goods are gone, or when the buyer refuses or has no coin.
5. It asks nothing about kind: a goblin with a buyer of its own people may use it.
6. TownScorer's bag term moves into it, so the wish is not counted twice.

Added by rpg-planner, 2026-12-26 (owner #1093 8086210617; rpg-designer's page of three ways per aim):
7. The design is ready, so code may start after the shared errand step. The pull is the worth of the goods and the fullness of the bag, raised by "coin wanted", at most 40; a small load stays under 20. Storing is not in the first version.
8. "Coin wanted" is ONE function, built here: the price of the best thing the body knows, wants and cannot pay, plus a reserve of a few meals, less its purse; from 0 to 1, times (0.5 + 0.5 x wealth drive). Selling, crafting and quests read it; nobody else counts it.
9. A shop's purse is refilled only by its own sales. A refused sale ends the errand.

## Out of Scope
Prices, shop purses, and the retirement of the town fallback.

## Acceptance Criteria
- A design from rpg-designer that meets the six bounds, with a design-fit reply if it adds a durable record.
- A real-kernel scenario, default flags, two or more kinds: a body with goods and a known buyer sells and stops; the control without the goal does not; a body that knows no buyer does not walk to one.

## Related Tickets
- TCK-20261123-A-BODY-KEEPS-ITS-FOOD-AND-SELLS-ONLY-FOR-A-PURPOSE-IT-HAS-FOR-THE-COIN (the "purpose for coin" definition is shared: one definition for both)
- TCK-20261225-A-BODY-WITH-GOODS-AND-NO-GOAL-IS-WALKED-TO-THE-NEAREST-TOWN

## Related Docs
docs/mechanics/03_economic_laws.md; docs/mechanics/04_strategic_cognition.md; docs/world_rules/material-economy/economy-exchange.md

## Related Stored Artifacts
Reading: /mnt/data2/rpg-measure/town-fallback/carrier_routes_reading.md

## Related Code Areas
src/ai/goals/scorers.py; src/ai/goals/opening_steps.py; src/engine/shop_sale.py; src/town/home_storage.py

## Assumptions / Open Questions
If the fallback's PR shows that it led to sales, this ticket moves up to follow it. The count separates sales made while the body held a hunger goal.

## Durable state, lifecycle and clocks
For the design. Expected: a goal in the existing project record, no new record.

## Problem
Goods a body does not need stay in its bag until it dies or gets hungry.

## Approach
A goal scored by the worth of the goods and the purpose of the coin.

## Revert Path
Revert the PR.

## Implementation Notes
**2026-12-28: takes in TCK-20261123-A-BODY-KEEPS-ITS-FOOD-AND-SELLS-ONLY-FOR-A-PURPOSE-IT-HAS-FOR-THE-COIN** (closed). Selling is parked. Still true: src/engine/shop_sale.py keeps a fixed 60 hunger of food. Both tickets need "what is the coin wanted for". Carry over: Food is never sold to buy the meal it could have been, with a control; the 60 moves to data.
**2026-12-28, rpg-planner (old tickets sorted for the creature-building milestone, owner #1093 8142389065): priority P1 -> P2.** Parked. Selling is parked by the owner. Keep in mind: Takes in 18.
## Test Summary
## Files Changed
## Completion Summary
