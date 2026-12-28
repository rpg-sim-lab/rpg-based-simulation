---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261228-A-HUNGRY-BODY-WITH-THE-PRICE-OF-A-MEAL-WORKS-ON-INSTEAD-OF-LOOKING-FOR-FOOD
artifact_type: plan
phase: inprogress
date: 2026-12-28
tags: [cognition]
---

# Plan: TCK-20261228-A-HUNGRY-BODY-WITH-THE-PRICE-OF-A-MEAL-WORKS-ON-INSTEAD-OF-LOOKING-FOR-FOOD

Written by rpg-planner. Route R3, one behaviour, no stored field, no new shared mechanism (no design-fit review needed).

## The rule
Earning is a way to food only while the inn would not serve the body. The one test is `admits(entity, "EAT")` (`src/engine/service_admission.py`). No new price check, no new constant, no flag.

## Changes
1. `src/engine/work_shift.py`, `shift_startable`: false when `admits(entity, "EAT")`. A held shift is not touched: it runs to its wage. Extend its docstring by one sentence.
2. `src/engine/building_arrival.py`: with change 1 `_work_building_arrival` returns None for a body that can pay and knows no inn in range, and `_hunger_arrival` ends the project. Check this path; change code only if it does not end. Correct the two docstrings that say such a body is given the shift. `held_work_is_threatened` comes after `shift_startable`: a body that can pay must not be kept on the project by a present threat, so ask the admission first.
3. `src/ai/goals/opening_steps.py`:
   - `shop_sale_in_reach`, `work_in_reach` and `_known_survivable_work` return None when `admits(entity, "EAT")` (one small private helper, one test).
   - `_earn_then_buy_step`: closed with a named constant reason, for example `CAN_ALREADY_PAY = "it can already pay for a meal: it lacks a place that sells one, not coin"`.
   - `_search_purpose`: "food" when the body can already pay.
   - `_search_step`: the extra class (buildings) is passed for a coin-keeping body in both purposes, so a body with coin and a diet with nothing to search for still looks for an inn.
4. `docs/mechanics/04_strategic_cognition.md`: in "The hunger arrival order" and in the paragraph on a step that earns first, say in one or two sentences that a body the inn would serve does not earn for a meal and looks for a place that sells one. Correct "The open earn step reads the same `shift_startable`" only if it is no longer true. `docs/mechanics/03_economic_laws.md` only if it states the old rule.

## What stays
- A body without the price, a body whose diet or kind the inn does not serve, and a body that knows an inn in range: as today.
- After the search has covered its whole area the goal says `NO_WAY_FOUND` (it exists). No return to shifts.
- The order of the steps, the search itself, wages and prices.

## Tests that change their claim (approved by this plan)
- `tests/unit/engine/test_hunger_arrival_at_a_shop.py::test_a_shop_arrival_gives_the_shift_when_the_nearest_inn_is_out_of_range_even_if_a_farther_one_is_in_it` holds a body with 5 coin. With the price in hand the visit now ends; the shift is given to the same body with 0 coin. Keep both rows.
- Another test may only change when it states the old rule in the same way (a body WITH the price of a meal earns). Name each in the ticket with one line why. Any other red test: stop and report it.

## Out of scope
Asking for news of a place, earning before the coin runs out, bodies that know an inn and still starve, the hunger drain, performance.

## SimQ
No new event: the closed step and the purpose are in the decision trace, and the starvation record lists the ways. The PR says what SimQ cannot see: that a body stopped earning because it can pay.

## Watch line for the PR
Watch: bodies that starve with 20 coin or more while standing at a workplace (7 in batch 52174106328). Wrong if: it stays at that level, or bodies with coin starve in the middle of a search more often than they did at work.
