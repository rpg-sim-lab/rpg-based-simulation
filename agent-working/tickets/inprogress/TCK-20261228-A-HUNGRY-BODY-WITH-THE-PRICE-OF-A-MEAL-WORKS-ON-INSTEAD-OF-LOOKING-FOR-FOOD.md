---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261228-A-HUNGRY-BODY-WITH-THE-PRICE-OF-A-MEAL-WORKS-ON-INSTEAD-OF-LOOKING-FOR-FOOD
phase: inprogress
date: 2026-12-28
tags: [cognition]
---

# TCK-20261228-A-HUNGRY-BODY-WITH-THE-PRICE-OF-A-MEAL-WORKS-ON-INSTEAD-OF-LOOKING-FOR-FOOD

## Title
A hungry body that already has the price of a meal, but knows no place that sells one, works shift after shift and starves

## Status
INPROGRESS

## Tier
standard

## Type
bug

## Priority
P1

## Route
R3

## Estimate
files 5; src small; layers 1

## Request Summary
Filed by rpg-planner on 2026-12-28 after testing-planner listed bodies standing on one tile in daily batch run 52174106328 (main e674c1aae). Read from the batch records and the source; nothing was run.

Guard 21 of crowded_frontier, seed 43: hungry from tick 1141, starving from tick 1901, at (30, 15) from 1200 to 2700, one tile from the town hall at (31, 15). Its coin goes from 26 to 68, one wage every 200 ticks.
The inn is 25 tiles away at (31, 40). When it began to starve it knew one way to eat, WORK_SHIFT; the true ways were INN_MEAL, FORAGE and WORK_SHIFT.

Bodies that began to starve with 20 coin or more, and stood still for the 600 ticks after: 23 in the batch before (run 52007441323), 7 in this one. The seven are guards, a merchant, a mage and a lizardfolk scout; six of them knew WORK_SHIFT alone (the merchant had an inn and is another case). In the batch before, a merchant with 290 coin did the same.
So the fault is older than this batch.

## Scope
1. An earn step counts as a way to food only while the body lacks the price of a meal. A body that can already pay for one lacks a PLACE, not coin: its earn step is closed with a typed reason, and the steps after it (search) may open.
2. The same test decides the sale half and the shift half of the step, and the search blocker that reads "a way to earn is known", so the two cannot disagree. Use the one admission rule for a meal, not a new price check.
3. A running shift is finished first, as the re-point to a meal does today.
4. The search such a body opens is for food, not for a place to earn.

## Out of Scope
- Asking another body where food is sold (the ask act for news of a place is its own mechanism; say in the plan whether it already helps here).
- Starting to earn before the coin runs out (TCK-20261125-A-BODY-THAT-CANNOT-AFFORD-ITS-NEXT-MEAL-STARTS-EARNING-WHEN-ITS-COIN-DROPS-BELOW-A-MEAL-PRICE).
- Bodies that know an inn and still starve; the hunger damage rate.

## Acceptance Criteria
- Real-kernel scene, at least two kinds that use an inn: a hungry body with the price of a meal that knows a workplace and no inn looks for food, finds the inn and eats. Control: the same body without the coin works its shift.
- A body without the price of a meal behaves as today.
- A body whose search has covered its whole area does not fall back to endless shifts without a recorded reason.
- The next daily batch: bodies that starve with 20 coin or more while standing at a workplace fall to about none.

## Related Tickets
- TCK-20261213-EIGHTY-NINE-GATE-BODIES-STAY-AT-MAX-HUNGER-WITHOUT-A-MEAL (this is one cause of its first shape)
- TCK-20261125-A-BODY-THAT-CANNOT-AFFORD-ITS-NEXT-MEAL-STARTS-EARNING-WHEN-ITS-COIN-DROPS-BELOW-A-MEAL-PRICE

## Related Docs
- docs/world_rules (SURV-06, EXCH-02); docs/mechanics/03_economic_laws.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261228-A-HUNGRY-BODY-WITH-THE-PRICE-OF-A-MEAL-WORKS-ON-INSTEAD-OF-LOOKING-FOR-FOOD/ (investigation.md, plan.md, test_plan.md)

## Related Code Areas
- src/ai/goals/opening_steps.py, src/engine/work_shift.py, src/engine/service_admission.py

## Assumptions / Open Questions
- That the one-tile standing is the shift itself (the wage arrives every 200 ticks) is read from the coin, not from a trace of the task.
- 2026-12-28: placed with the collapse tickets in the worker order (body needs come first, #1093 8118261397).

## Durable state, lifecycle and clocks
None expected.

## Problem
src/ai/goals/opening_steps.py:167: the earn step is open for any body that knows a workplace, whatever coin it holds; the search step is closed while any earlier step is open.

## Approach
The earn step, the shop sale before it and the arrival that starts a shift all ask the inn's own admission rule first: a body the inn would serve does not earn for a meal, it looks for the inn (plan.md).

## Revert Path
Revert the PR; no stored state.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
