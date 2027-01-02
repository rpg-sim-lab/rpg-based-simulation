---
status: active
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20261229-EATING-GEAR-AND-POTIONS-TAKE-TIME
artifact_type: plan
tags: []
---

# Where the build of B1 and B2 differs from the plan

1. **One meal question.** `src/engine/meals.py` answers per source (`carried_meal`, `corpse_meal`, `inn_meal_offer`), not with one
   `meal_offer(state, body, target, what, taken)`. The dispatcher and `taken` come with the `consume` sort in B3, which is the first
   caller that would need them.
2. **No `eat` row yet.** The row and the sort `consume` go in together in B3 (ruling 11), with the check that food without a
   consume row stops the load. No half sort.
3. **Who the inn serves** (diet, coin-keeping kind, purse) stays in `service_admission`, which the bed shares.
4. **Not asked to `meals.py`:** the food kept back when selling (`shop_sale`), the node-food checks (`known_places`, `need_paths`,
   `opening_steps`, `starvation_record`: gathering, not a meal), the ordering of carcass loot and `kind_group`.
5. **Old hunger lines 50, 60 and 80** (`routine.py`, `intake.py`, `work_queue.py`) only set urgency or queue order and start no
   meal. Nothing was moved.
6. **`under_blows`** does not read a skill's longer range or a wall between.
7. **The walk off a door is a held move** (`STEP_OFF_DOOR`, `core/busy.py`), not a bare walk target: the strategic pass re-pointed a
   bare one at the project's node before the brain's next turn. For B3: a plan that re-points a walk on the tick a meal starts would
   stop the meal (`moved`), so check the strategic walk writers against a running `consume` row.
