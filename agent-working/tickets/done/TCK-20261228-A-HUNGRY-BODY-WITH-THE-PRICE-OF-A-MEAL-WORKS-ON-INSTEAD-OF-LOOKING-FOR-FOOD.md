---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261228-A-HUNGRY-BODY-WITH-THE-PRICE-OF-A-MEAL-WORKS-ON-INSTEAD-OF-LOOKING-FOR-FOOD
phase: done
date: 2026-12-28
tags: [cognition]
---

# TCK-20261228-A-HUNGRY-BODY-WITH-THE-PRICE-OF-A-MEAL-WORKS-ON-INSTEAD-OF-LOOKING-FOR-FOOD

## Title
A hungry body that already has the price of a meal, but knows no place that sells one, works shift after shift and starves

## Status
DONE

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
- One test, `admits(entity, "EAT")`: the shift start (`shift_startable`), the sale half, the shift half, the search blocker's known workplace, the earn step's closed reason (`CAN_ALREADY_PAY`) and the search's purpose ("food") all read it. No new number, flag, event or stored field.
- At a workplace or an emptied shop, a body that can pay and knows no inn in range now ends its project, with a present threat too. The admission is asked before the shift and the threat check.
- The search's extra building class is now passed for every body that keeps coin, in both purposes.
- Fatigue: no fatigue or recover path calls the changed functions, so no body earns for a bed in a new way or loses one.
- One existing test changed its claim, as plan.md approves: `test_a_shop_arrival_gives_the_shift_when_the_nearest_inn_is_out_of_range_even_if_a_farther_one_is_in_it` held 5 coin and expected a shift. It now has two rows: 0 coin gets the shift, 5 coin ends the visit.
- A second existing test changed its claim, by rpg-planner's ruling: `test_a_town_hall_with_work_and_no_meal_gives_the_shift_on_either_law` expected a shift for a body with 0 coin under both payment laws. Under CLAMP the inn feeds it for nothing, so it has no reason to earn. It is now `test_a_broke_body_at_a_workplace_gets_the_shift_only_if_the_law_would_not_feed_it`: ATOMIC gives "WORK", CLAMP gives no act and ends the project.
- Not in this change: asking another body for news of where food is sold.
- New scene `test_an_exhausted_hungry_body_eats_between_its_shifts.py` (for TCK-20261213-A-COLLAPSED-BODY-WOKEN-BY-HUNGER-CHOOSES-WORK-AND-COLLAPSES-AGAIN): with a known inn it eats there between any two shifts and ends less hungry; with no inn it works one shift in 900 ticks and lives. The first version expected one shift in 900 ticks with a known inn too and was corrected by rpg-planner, because two shifts with a meal between them are right.
- The first control of that scene hid the hall from memory only, but the body saw it from one tile away; the control is now a hall that does not hire.

## Test Summary
- Queued check q999 on 8f9a25e5fd: mypy passed; tests "977 passed, 1 xfailed, 1 warning".
- Queued check q1003 on 07ccbdd4c7 (the exhausted-body scene and the with-coin scene): mypy passed; tests "5 passed, 1 warning".

## Files Changed
- `src/engine/work_shift.py`, `src/engine/building_arrival.py`, `src/ai/goals/opening_steps.py`
- `tests/mechanic_scenarios/test_a_hungry_body_with_coin_looks_for_an_inn.py` (new; human and goblin, window 280 ticks)
- `tests/unit/engine/test_earn_shift.py`, `tests/unit/engine/test_hiring_and_shop_places_are_known_places.py`, `tests/unit/engine/test_hunger_arrival_at_a_shop.py`
- `docs/mechanics/04_strategic_cognition.md`
- `tests/mechanic_scenarios/test_an_exhausted_hungry_body_eats_between_its_shifts.py` (new)

## Completion Summary
A body that can already pay for a meal no longer earns for one: it ends the visit to the workplace and looks for an inn. Proven by a real-kernel scene on two kinds with a control. A second scene shows that the same rule ends the loop of shift, collapse and shift. How many bodies with coin still starve at a workplace is read in the next daily batch.
