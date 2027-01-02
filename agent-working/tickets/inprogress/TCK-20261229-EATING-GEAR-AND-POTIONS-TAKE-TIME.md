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
Steps B1 and B2 of delivery B are built. B3 (all three meals take the 20 ticks of the `eat` row) is built but **not finished**:
tests in the scene trees are still red (see Test Summary). B4 and B5 are not built (B5's divergence 2.381 is written).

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
Expectations changed, because no meal begins while an enemy that can strike the body from where it stands acts against it (the rule of
SURV-07 stays):
- `test_low_hp_retreat_gate`: the cornered body beside a closing hostile waits, and eats once the hostile stands still.
- `test_surv07_precedence_grid`: the two presence-skip rows "hostile closing, no way out" (pressing and calm) wait, then eat;
  `starving_equal_closer` keeps its two bids with the enemy closing from outside its own reach, and there the body still eats.

B3, changed because a meal is an action of the `eat` row (no test dropped):
- `test_held_eat_failure_ends_task`: the action step refuses or ends the meal; the routing phase has no EAT rule left.
- `test_free_meal_removed`, `test_biological_needs`: the meal is asked of the action step (`tests/helpers/meal.py`); a meal spends no
  readiness; the inn meal stamps `last_meal_tick`.
- `test_carcass_and_meat`, `test_loot_respects_the_food_taboos`, `test_service_admission`, `test_own_land`,
  `test_no_meat_decay_record_for_a_readded_carcass`: ask `meals` (the router's meal functions are gone).
- `test_act_table`, `test_action_step_shared_parts`, `test_true_map_place_lookups_have_an_allowlist`, `test_meals`: EAT is an act of
  the table, the row has its stamina answer, moved lookups, the offer takes the tick.
- `test_lodging_leave_and_indexes`: the lodger's meal is waited for.
- New: `test_meal_action`, scene file `test_a_meal_takes_time`.

Open (queued run on commit 0aba52539d, scenes and integration: 24 failed, 3 errors; only the names were read, causes not checked):
`test_act_proposal_services_once_through_the_real_tick` (EAT cases), `test_an_exhausted_hungry_body_eats_between_its_shifts`,
`test_a_decaying_body_leaves_its_goods` (errors), `test_a_followed_body_eats_only_when_its_hunger_presses`,
`test_a_carcass_eaten_on_its_decay_tick_leaves_on_time`, `test_a_starving_helper_with_food_has_eaten_before_its_first_step`,
`test_a_woken_lodger_with_gold_is_charged_only_when_it_lies_down_again[inn]`,
`test_a_wolf_at_its_meal_does_not_leave_it_for_the_next_body`, `test_main_a_hungry_meat_eater_..._at_the_carcass`,
`test_the_heir_gets_what_is_left_after_the_trades_of_the_death_tick`, integration
`test_a_broke_hungry_worker_earns_and_then_eats` (present threat case). Probably one-tick expectations; not verified.
`test_bravery_quartile_combat_rate_2x` fails without the branch too. Also open:
`test_lodging_no_bed_and_arrival::test_a_starving_resting_lodger_gets_the_same_decisions...` (cause not read).
Not run on the final head: unit trees content, core, world, strategic, tactical, ai, tools, observability; architecture; static.

## Files Changed
B3: `git diff c337447f08..HEAD`.

## Completion Summary
Not started.
