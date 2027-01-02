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

## B3, the end of the build

8. **Room for a meal.** `sleep_debt.stays_awake` is the one "stays awake for N ticks" question (shift and meal). The `eat` row names
   `not_begun: collapse_due`, with a load check. Hunger does not wake a sleeper with no room; the wake keeps a margin of 2 ticks
   (`interruption._TICKS_TO_START`), or the meal would be barred on the tick it is asked for.
9. **Not mended (report, rpg-planner decides):** a meal asked for and not yet started is dropped by an ordinary new plan
   (`ask_stop` treats every asked act as waiting), although a running meal outlives it.
10. **Open:** the lodging compare (debt 90, hunger 97, 3 rations, 60 ticks): both arms eat two meals, but the second starts at
    tick 29 with a bed and 31 without.

Changed old tests of this part (none dropped): the EAT cases of `test_act_proposal_services_once_through_the_real_tick`,
`test_a_carcass_eaten_on_its_decay_tick_leaves_on_time`, `test_the_heir_gets_what_the_dying_body_still_holds`,
`test_a_decaying_body_leaves_its_goods`, `test_a_helper_walks_to_the_told_place`, `test_a_near_beast_that_did_nothing_starts_no_fight`,
`test_hunting_kill_to_meat`, `test_a_hungry_sleeper_gets_up_to_eat` (a lodger pays the meal in bed and keeps the night),
`test_a_broke_hungry_worker_earns_and_then_eats`, `test_a_body_that_backs_off_keeps_its_course` (the hungry arm begins a meal, the
peckish one none), `test_building_services_land_with_their_action`, `test_action_rows`,
`test_a_held_action_is_interrupted_at_its_hold`, `test_hunger_wakes_a_sleeper`, `test_a_walk_step_ends_a_held_sleep`,
`test_a_new_plan_stops_the_work`, `test_biological_needs`, `test_service_refusal_blocker`.
