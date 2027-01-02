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
10. **Lodging compare, cause:** the outdoor body lies on a door tile and walks off it before a meal of carried food (B1); the lodger
    is inside. The test now compares the order of decisions and the number of meals, with a start gap under one thinking turn.

## The red scenes, causes (run 5)

11. **Woken lodger with gold:** the end of the meal wakes the body before the strategic pass chose anything; the empty decision cleared
    the ended mark and the lodger left, then paid for a bed again. **Not mended, red, rpg-planner decides.** Tried: keep the mark for a
    lodger with no project and a debt at or above the wake line. That turned four inn cases of `test_a_broken_rest_is_taken_up_again`
    (from main) red, because they expect an inn lodger to get up after its meal. Keeping the paid night over a walk out needs a saved
    field, which this ticket may not add.
12. **Kill to meat:** nothing stopped the second meal; it began when the first ended. The window (kill + 60) ended 10 ticks before it.
13. **Decaying carcass:** meat on a decaying body never lies on the ground (the `MEAT_DECAYED` sink takes it); the new assertion was
    wrong. Not a fault. The test now reads hunger for "no meat is given".
14. **Peckish dwarf:** it chose the meal on a turn with no threat read (wolf at 11 tiles), so it was out of danger. The test asserts that
    no meal is chosen in danger, and keeps the two older assertions.
15. **B4, `last_meal_tick` removed.** `carried_meal`, `corpse_meal` and `inn_meal_offer` lost their tick argument. The starvation
    record keeps its own, observed. `service_delta` still takes a tick it no longer reads (left). Digest v14; recorded pins:
    `FIXTURE_DIGEST_V14` and `_V14_WOUNDED` in `test_proof_digest_contract`, read from that test's own failure output.
    The measuring tools only copied the field; none computed from it, so none had to read a meal event.

Changed old tests of this part (none dropped): the EAT cases of `test_act_proposal_services_once_through_the_real_tick`,
`test_a_carcass_eaten_on_its_decay_tick_leaves_on_time`, `test_the_heir_gets_what_the_dying_body_still_holds`,
`test_a_decaying_body_leaves_its_goods`, `test_a_helper_walks_to_the_told_place`, `test_a_near_beast_that_did_nothing_starts_no_fight`,
`test_hunting_kill_to_meat`, `test_a_hungry_sleeper_gets_up_to_eat` (a lodger pays the meal in bed and keeps the night),
`test_a_broke_hungry_worker_earns_and_then_eats`, `test_a_body_that_backs_off_keeps_its_course` (the hungry arm begins a meal, the
peckish one none), `test_building_services_land_with_their_action`, `test_action_rows`,
`test_a_held_action_is_interrupted_at_its_hold`, `test_hunger_wakes_a_sleeper`, `test_a_walk_step_ends_a_held_sleep`,
`test_a_new_plan_stops_the_work`, `test_biological_needs`, `test_service_refusal_blocker`.
