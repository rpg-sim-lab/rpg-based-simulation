---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261229-EATING-GEAR-AND-POTIONS-TAKE-TIME
phase: inprogress
date: 2026-12-29
tags: []
---

# TCK-20261229-EATING-GEAR-AND-POTIONS-TAKE-TIME

## Title
Eating takes time, and a visit to an inn is one meal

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
files 15; src 60-200; layers 3

## Request Summary
2027-01-02: second of two deliveries; changing gear is TCK-20270102-CHANGING-GEAR-TAKES-TIME and comes first. The plan is stored with this ticket.

A body eats, changes gear or drinks at once today. Each becomes a row of the common action record. Owner: way C and its first numbers #1093 8171370268, the wakes 8171585807, a deal is settled at its end 8173992764.

## Scope
1. The sort consume and the row `eat`: food from the bag, a corpse and an inn meal, all in one step. An item's row names the action that uses it.
2. Eating neither needs nor empties the bar; hunger never wakes a body from its meal.
3. A body eats at the inn's door for the length of its meal and leaves (rpg-designer, 2027-01-01).
4. One meal at a time; after each meal the body asks again whether it is hungry enough to begin (rpg-designer, 2027-01-02). Closes TCK-20261205-A-RAIDER-BUYS-A-SECOND-INN-MEAL-AT-HUNGER-24.
5. The saved tick of the last meal goes, and the tools that read it read the meal event. Closes TCK-20261109-AN-INN-MEAL-DOES-NOT-STAMP-LAST-MEAL-TICK.
6. The inn meal's price and effect are values of a service row.
The potion's row comes with TCK-20261228-A-HEALING-POTION-HEALS-NOBODY.

## Out of Scope
Trade, work, sleep.

## Acceptance Criteria
- Real kernel, default flags, two kinds or more, judged by the final result, with a control: the effect is there only after the last tick, and a hard hit before it stops the action.
- Every length, price, limit and attribute is a value of the action's row; changing the row alone changes the game, and a wrong value stops the load.
- The PR body has the Watch / Wrong if line, the SimQ coverage line and the design-fit line.
- A very hungry body finishes its meal; a stopped meal leaves the food in the bag.
- Never two meals of one body in one tick, and no second inn meal in the same visit.
- All four door tiles of an inn are held for less than 10% of the day in the daily report.

## Related Tickets
- TCK-20261229-EVERY-ACTION-TAKES-TIME-EPIC
- TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING (first)
- TCK-20261101-A-WALKER-WAITS-AT-A-DOOR-TILE-AN-AWAKE-HOLDER-KEEPS (its count and rule first)

## Related Docs
docs/mechanics/01_entity_anatomy.md; docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
The design is the plan of TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING; this ticket gets its own short plan before it starts.

## Related Code Areas
The place for actions built by the first change; the survival, equipment and item systems.

## Assumptions / Open Questions
Where a body stands while eating depends on the count of who holds the door.

## Durable state, lifecycle and clocks
No new saved field: the record of the first change is used as it is. If one is needed, stop and ask the planner.

## Problem
Food, gear and potions act in the tick they are asked for, also in the middle of a fight.

## Approach
Rows and two sorts on the record that exists.

## Revert Path
Revert the PR.

## Implementation Notes
Steps B1 to B5 of delivery B are built. All three meals take the 20 ticks of the `eat` row; B5 added the proof scenes and the
documents and changed no behaviour.

- **B4:** `last_meal_tick` is gone from the state, the update, the builder and the two measuring tools that copied it; an old
  checkpoint loads and drops it. Proof digest `flat-sha256-v14`; new pins `FIXTURE_DIGEST_V14` and `_V14_WOUNDED`.

- **B3:** sort `consume`, row `eat`, food items name it (load check). `meals.meal_offer` is asked at the start and again at the end.
  The row's new field `report_releases` says whether a reported cry pulls a body off it (no for a meal); the act table no longer says it.
  A body with food in its bag that asks for an inn meal eats from the bag. A later body at a carcass finds what this tick's earlier
  one left. A lodger is not put out of bed by the end of a meal alone. No land check for passing carried food, as before.

- **B1:** no meal of the bag, a carcass or an arrival begins under blows (`tactical_rest.meal_to_begin`). A body in a door walks off
  it before a meal of carried food or putting gear on (`tactical_objective.walk_off_the_door`); corpse and inn meals are exempt.
- **B2:** `src/engine/meals.py` is the place that says whether food can be eaten, what it takes and gives. The inn meal's price and
  relief are the row `inn_meal` (`data/content/world/service_rows.yaml`). The meal's payment also completes the hunger visit.
- Where this differs from the plan, and the old hunger lines that start no meal: `plan_build_notes.md` in the stored artifacts.

- **The walk off the door is a held move** (`STEP_OFF_DOOR`): it replaces the act in hand or the request for one, the strategic pass
  does not re-point it, and its arrival wakes the brain. Without this a gatherer whose wood stands on a door tile stepped off, was
  walked back by its project before the brain's next turn, and never ate.

## Test Summary
Queued run on commit c5b7414fe8 (the touched scene files, `tests/unit/world`, `content`, `systems`, `tools`, `tests/architecture`,
`tests/static`, `tests/simulation_quality`): 5393 passed, 67 skipped, 1 xfailed, mypy clean on the one file asked. The other unit
and integration folders were not run again on that commit; no file under `src/` changed in B5. Code-health check: nothing new or
worse. Import contracts: 18 kept, 0 broken. Known red, left: `test_bravery_quartile_combat_rate_2x` (0.2621 against 0.2001), which
fails without the branch too.

### Tests changed on purpose
Every old test this delivery changed against main. None was dropped.

**New length of a meal**
- `test_a_broke_hungry_worker_earns_and_then_eats`: the window holds two meals.
- `test_a_helper_walks_to_the_told_place`: the meal at the place takes its ticks.
- `test_a_near_beast_that_did_nothing_starts_no_fight`: the meal lasts into the watched window.
- `test_hunting_kill_to_meat`: the window ended before the second meal.
- `test_lodging_leave_and_indexes`: the lodger's meal is waited for.
- `test_act_proposal_services_once_through_the_real_tick`: the meal is read on its last tick.
- `test_a_carcass_eaten_on_its_decay_tick_leaves_on_time`: the meal is staged to end on the decay tick.
- `test_the_heir_gets_what_the_dying_body_still_holds`: the meal is staged to end on the death tick.

**Argument or name only**
- Price and relief of an inn meal are read from `tests/meal_values`: `test_starving_subject_eats_past_a_hitter_left_behind_through_the_real_kernel`,
  `test_starving_wounded_merchant_eats_through_the_real_kernel`, `test_a_broke_hungry_worker_that_earned_goes_to_the_meal_not_a_second_shift`,
  `test_a_non_coin_body_is_never_sent_to_an_inn_it_is_refused_at`, `test_a_question_with_nobody_to_ask_takes_no_place`,
  `test_hunger_satiation`, `test_a_hungry_body_with_coin_looks_for_an_inn`, `test_an_idle_body_leaves_the_door`,
  `test_need_scorers`, `test_coin_settings`, `test_hiring_and_shop_places_are_known_places`, `test_held_panic_falls_through`,
  `test_objective_pursuit_coverage`.
- The corpse reach moved: `test_a_hungry_body_eats_food_in_reach`; `tuning_literal_allowlist` (renamed row, price rows removed,
  one `not_tuning` row for the two ticks before a meal).
- The meal functions are in `meals` and take no tick: `test_carcass_and_meat`, `test_loot_respects_the_food_taboos`,
  `test_no_meat_decay_record_for_a_readded_carcass`, `test_own_land`, `test_admission_includes_keeps_coin`,
  `test_building_services_serve_only_people`, `test_service_admission`.
- Digest scheme v14: `test_canonical_digest_equals_reference`, `test_fight_record`, `test_hash_scheduler`,
  `test_proof_digest_contract`, `test_proof_digest_populated_parity`, `test_benchmark_record`, `test_long_run_record`.
- The removed last-meal field: `test_wolf_starve_kit`.

**Stage moved**
- `test_a_hungry_hunter_goes_after_the_prey_it_senses`: the prey stands at -26, so it does not strike during a 20-tick meal.
- `test_a_walk_step_ends_a_held_sleep`: the sleep debt leaves room for a meal.
- `test_a_held_action_is_interrupted_at_its_hold`: a real body.
- `test_biological_needs` (engine and strategic), `test_free_meal_removed`, `test_service_refusal_blocker`,
  `test_building_services_land_with_their_action`: the meal is asked of the action step (`tests/helpers/meal.py`).
- `test_a_new_plan_stops_the_work`: a sale stands where a meal stood.

**Expectation changed**
- `test_low_hp_retreat_gate`, `test_surv07_precedence_grid`: no meal begins under blows; the body waits, then eats.
- `test_a_body_that_backs_off_keeps_its_course`: the hungry arm begins a meal and has left; the peckish one begins none.
- `test_a_decaying_body_leaves_its_goods`: meat on a decaying body never lies on the ground; hunger is read instead.
- `test_a_hungry_sleeper_gets_up_to_eat`: an inn guest that gets up to eat pays the meal and then the bed again.
- `test_held_eat_failure_ends_task`: the action step refuses or ends the meal; the routing phase has no EAT rule.
- `test_act_table`: EAT is an act of the table and is not released by a report.
- `test_action_step_shared_parts`: the `eat` row has its stamina answer.
- `test_action_rows`: `consume` is a valid sort; the wrong values the load refuses changed.
- `test_free_meal_removed`: a meal spends no readiness.
- `test_hunger_wakes_a_sleeper`: no wake without room to finish the meal.
- `test_lodging_no_bed_and_arrival`: the order of decisions and the number of meals are compared.
- `test_true_map_place_lookups_have_an_allowlist`: moved lookups.

**Changed by the two riding tickets** (not this ticket): `test_review_record`, `test_the_review_record_through_the_real_kernel`,
`test_daily_report_stand`.

**New test files:** `test_meal_action`, `test_meals`, `test_a_meal_begins_off_the_door_and_not_under_blows`, the scene file
`test_a_meal_takes_time`; for the riding tickets `test_the_record_shows_needs_and_the_running_action`, `test_daily_report_restarts`.

## Files Changed
`git diff --stat` of the branch against main.

## Completion Summary
Built, not closed. Per acceptance criterion:
1. Real kernel, two kinds, control, effect only after the last tick, a hard hit stops it: **met** (`test_a_meal_takes_time`: carcass
   meal, hard hit from bag and carcass, inn paid on the last tick, closed inn).
2. Values are rows, a changed row changes the game, a wrong value stops the load: **met**
   (`test_the_length_and_the_price_of_an_inn_meal_follow_their_changed_rows`, `test_action_rows`, `test_meals`).
3. PR body lines: the planner writes the PR. Watch: meals a day, starved, wages, sales, all four door tiles held. Wrong if: a body
   begins and stops the same act three times in a row, a tick holds two meals of one body, or starvation rises.
4. A very hungry body finishes; a stopped meal leaves the food: **met** (the hunger-95 scenes, bag and carcass).
5. Never two meals in one tick, no second inn meal in the same visit: **met** (the visit scenes, `test_meal_action`).
6. All four door tiles held less than 10% of the day: **not measured** (needs a batch run).

Known limits:
- An inn guest woken by hunger pays its meal and then a bed again.
- The "under blows" check does not read a skill's longer range or a wall between.
- Only the inn door is held for the meal.
- An inn serves fewer guests per hour.
- A meal asked for and not yet started is dropped by an ordinary new plan.
- After a visit a body may choose hunger again at about 24 and buy a second meal (the ruled "ask again"; see
  TCK-20261205-A-RAIDER-BUYS-A-SECOND-INN-MEAL-AT-HUNGER-24).
