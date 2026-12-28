---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261228-A-HUNGRY-BODY-WITH-THE-PRICE-OF-A-MEAL-WORKS-ON-INSTEAD-OF-LOOKING-FOR-FOOD
artifact_type: test_plan
phase: inprogress
date: 2026-12-28
tags: [cognition]
---

# Test plan: TCK-20261228-A-HUNGRY-BODY-WITH-THE-PRICE-OF-A-MEAL-WORKS-ON-INSTEAD-OF-LOOKING-FOR-FOOD

## Scene (real kernel, `run_with_control`), new file `tests/mechanic_scenarios/test_a_hungry_body_with_coin_looks_for_an_inn.py`
- Kinds: human and goblin (both keep coin); any second coin-keeping kind whose diet the inn serves is fine if goblin is refused by the town.
- Stage: one body, hunger past the pressing line, it knows ONE place, a workplace that can pay (its sign shows work); an inn stands out of its sight but near enough to be found by its search inside the window. No food node, corpse or carried food.
- Treatment: coin = the price of a meal (read the constant). Result: it finds the inn, hunger falls by a meal, coin falls by the price, and it never starts a shift.
- Control: the same body with 0 coin. Result: it starts its shift at the workplace and its coin rises by the wage.
- Final results are read from the state, not from the plan. Keep the window as short as the walk allows; give the ticks in the ticket.

## Unit rows
- Earn step: the four cases of (can pay or not) x (shop known or work known): open or closed, with the typed reason.
- The step and `ways_in_reach` agree in all of them.
- Search: opens with purpose "food" for a body that can pay and knows only a workplace; "earn" for the same body without coin and with no known workplace (as today); a body that can pay with a present threat at the workplace is not held by the blocker; a coin-keeping body whose diet has nothing searchable still opens the search.
- Arrival: a body that can pay and knows no inn in range ends its project at the workplace and at the shop with nothing left to sell; without the coin it gets the shift; a shift in progress is not cut when the body has the price from the start.
- Searched out: the goal says `NO_WAY_FOUND`, no shift.

## Queue check (one kit)
tests/unit/ai, tests/unit/engine files that name the changed functions, the new scene and the scenes for hunger, search and work, tests/simulation_quality, and mypy on the changed files.
