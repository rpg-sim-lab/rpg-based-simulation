---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261228-A-HUNGRY-BODY-WITH-THE-PRICE-OF-A-MEAL-WORKS-ON-INSTEAD-OF-LOOKING-FOR-FOOD
artifact_type: investigation
phase: inprogress
date: 2026-12-28
tags: [cognition]
---

# Investigation: TCK-20261228-A-HUNGRY-BODY-WITH-THE-PRICE-OF-A-MEAL-WORKS-ON-INSTEAD-OF-LOOKING-FOR-FOOD

Read in the source on main 5e865ca30 by rpg-planner. Nothing was run.

1. `EatScorer` (`src/ai/goals/scorers.py`): with no known inn in range the hunger goal goes to `opening_steps`. The first open step wins, the search is last.
2. `_earn_then_buy_step` opens for any body that knows a shop or a workplace. It never asks whether the body can pay already. So the search never opens.
3. The second half of the loop is at the workplace. After a shift, `_work_building_arrival` (`src/engine/building_arrival.py`) sends the body to a meal only when it knows an inn in range (`meal_in_reach`). Otherwise `shift_startable` is still true and it starts the next shift on the same project. Closing the step alone would not end the loop.
4. While a hunger project points at the workplace, `_search_blocker` keeps the search closed ("a need project that serves the need is current"). So the arrival must END the project; then the next decision opens the search.
5. `ways_in_reach` (the starvation record and the food observation) reads the same two finders, `shop_sale_in_reach` and `work_in_reach`. A test inside the finders keeps the step and the record equal.
6. `_search_purpose` says "earn" for every coin-keeping body whose earn step is closed. With the price of a meal that is the wrong word: the body looks for food. The purpose also decides whether buildings count for a body whose own diet has nothing to search for; such a body with coin still looks for an inn, which is a building.
7. Asking others does not help here: the ASK step is always closed ("no social path"). Telling of a place face to face is TCK-20261228-ONE-BODY-TELLS-ANOTHER-OF-ONE-PLACE-FACE-TO-FACE (milestone 2).
8. When the search meets an inn, the inn becomes a known place, `EatScorer` finds it and the route re-points the search project (`repoint_search_to_known_way`). This exists already.

World rules: SURV-06 says a way must exist within reach and that a body that cannot pay may starve; EXCH-02 says a person without money may earn it. Neither makes a body with money work for a meal.
