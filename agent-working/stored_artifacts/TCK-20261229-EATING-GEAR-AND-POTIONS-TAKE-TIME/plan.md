---
status: active
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20261229-EATING-GEAR-AND-POTIONS-TAKE-TIME
artifact_type: plan
tags: []
---
# Implementation Plan — TCK-20261229-EATING-GEAR-AND-POTIONS-TAKE-TIME

This is delivery B; delivery A is TCK-20270102-CHANGING-GEAR-TAKES-TIME and is merged first, with the whole of the shared design below.

## Shared system (rpg-private#2 8303224790)
- **Builds on:** acts that take time: the action row, the running record, the act table, the start and end steps, the wakes of a busy body and the head start in the choice. Hunger stays an ordinary goal of the choosing between wishes.
- **Adds to it, for every act:** several eaters at one target each get what the others left; a typed reason also when a start is refused because the place is not open; whether a report may pull a body off an act can be read from the running record.
- **Its own, and why:** what a meal does at its end (hunger, healing, its price), the three sources of food and "one meal a visit". Only food has these. Before a fourth source is written, ask whether the three are one `meals` answer.

## Summary
Two deliveries, two PRs, B after A is on main.
- **A, changing gear takes time:** a weapon takes 5 ticks to put on, armour 20. 
- **B, eating takes time:** a meal from the bag, at a corpse or at an inn takes 20 ticks, and one visit to an inn is one meal. B also closes TCK-20261205-A-RAIDER-BUYS-A-SECOND-INN-MEAL-AT-HUNGER-24 and, if the designer agrees, TCK-20261109-AN-INN-MEAL-DOES-NOT-STAMP-LAST-MEAL-TICK.

In both, nothing is worn, eaten or paid before the last tick, a hard hit stops the act and nothing is lost, and none begins under blows. No new saved field.
Code read at `/mnt/data2/rpg-wt/mend-gear` 3ddd323f4e; nothing was run. Find lines by name. Paths are under `src/`.

## Today
| Act | How it goes | Where |
|---|---|---|
| Carried food | One tick, empties the bar | `engine/tactical_rest.py`, `food_at_hand`; `engine/domain/core_actions.py:85-103` |
| Corpse | The same; the task holds `corpse_id`; reach 2.0 tiles | `engine/tactical_avoid.py:100`; `core_actions.py:106-138` |
| Inn meal | The same; price 5, hunger -60, no stock | `engine/building_arrival.py:74`; `engine/building_services.py:89-92`; `engine/domain/action_router.py:29-51` |
| Gear, also just bought | One item a turn, only when nothing else is compared; empties the bar | `tactical_rest.py`, `gear_at_hand`; `engine/wear.py:26-32` |

The scheduler still holds back a body with a short bar; only INTERACT is free (`engine/scheduler.py:230`).

**Why a body buys twice:** the meal does not end the visit. At the next decision the hunger project still stands at the inn, and `_hunger_arrival` ends it as fed only below `hunger_need_floor`, 20 (`building_arrival.py:71`). At 24 it buys again.

## Shared design

**Act table.** A new leaf `core/act_table.py`, one row per act that asks for a record:

| Act | Sort | Target by payload key, in order | With no key | A report may pull it off |
|---|---|---|---|---|
| INTERACT | take | `target_id`: NODE, GROUND_ITEM, CORPSE, CHEST | none | yes |
| WORK | work | `target_id`: BUILDING | none | yes |
| REPAIR | mend | `target_id`: BUILDING | SELF | yes |
| EQUIP (A) | wear | | SELF | yes |
| EAT (B) | consume | `corpse_id`: CORPSE; `target_id`: BUILDING | SELF | no |

It needs the key and the last column: EAT names a corpse and a building by two keys, and `_RELEASABLE_ACTIONS` leaves a meal out on purpose (`engine/danger_reports.py:60`).
Generated from it: `ACTION_REQUESTS` (`core/busy.py:25`); the request part of `ACTS_NEEDING_NO_BAR` and the "it only asks" list (`action_router.py:26, 76`); the exemptions in `_survival_action_ends` (`engine/pipeline_phases/actions.py:91`); the scheduler's bar gate; `_holds_act_task` (`engine/tactical.py:172`); `_RELEASABLE_ACTIONS`; the branches of `requested_action` (`engine/pipeline_phases/body_actions.py`). Acts without a record (SLEEP, SELL, BUY, LESSON) stay listed by hand.

**Head start for every sort.** Today only "carry on" gets it while an action runs, and a body without a project has no such proposal (`core/decision_bids.py:270`; `engine/decision/decide.py`, `carry_on_proposal`).
- `ActionRequest` moves to `core/action_record.py`; `Proposal` gets an optional `request`.
- The held one is the proposal whose request equals the running record; if there is none, carry-on.
- Gear makes no proposal and may have no project, so matching alone cannot protect it. A body with a running action and no project also offers carry-on, at the bid `floor` (below it `_held_bonus` gives nothing). `may_carry_on` stays.
- This also changes other acts of bodies without a project; say so in the PR body.

**Goods taken in a tick.** `taken` becomes `target -> {item: quantity}`, not a count. Nodes, ground items, corpses and, in B, food read what is left. `_start` gets the real `taken`, not `{}`.

**Open and end.** `open` = place and goods: the building works and serves this body, the goods are there. `end` = coin and price. `_Thing` gets a typed `reason` when it is not open; the stop and the end write the same one, so a closed inn or smith says so.

**`_Turn`** holds one staged `EntityUpdate` in place of its own transfer, stamina and similar fields; `applied_to` uses `EntityUpdate.merge`. The chest update and `taken` stay beside it: one belongs to the world, the other to the phase. `engine/access_audit/declarations.py:61` names every part it can write (A adds `eu:equipment`; `eu:navigation` if the reason goes there).

**Transfers.** `_used_up_result` (`core/conservation.py:218`) passes every typed effect the intent carries, also at a corpse, through one helper shared with `_service_result`, which already lists them.

**`bar` and stamina.** `bar` says only what the readiness bar does. `stamina_comes_back` (`engine/action_apply.py:35`) asks for "a running action, unpriced, no strike" instead of `bar_waits`. No row's answer changes.

# Delivery B — Eating takes time

Row: as `put_on_armour`, but `id: eat`, `sort: consume`, `serves_need: hunger`, no `quicker_with`. `serves_need` already keeps hunger from waking the eater.

### Step B1 — Brain filter and door helper (M)
**Files:** `tactical.py`, `tactical_threat.py`, `tactical_objective.py`, `body_actions.py`.
**Change** (meals still take one tick):
- `_under_blows` of `body_actions.py` moves to `tactical_threat.py`, so the brain and the start ask one function. While it holds, `_ready_proposals` leaves out a meal that would begin; farther danger compares as today (SURV-07).
- The walk inside `step_aside_update` (`tactical_objective.py:80`) becomes a helper, without its "walks elsewhere for a project" test. `_act_at_hand` uses it: on a door tile with a free tile the body steps there before carried food or gear; else it begins where it is. Corpse and inn meals are exempt.

**Verify:** `test_surv07_precedence_grid.py`, `test_idle_body_steps_off_the_door.py`; new: both door cases for food and gear; no meal offered under blows, one with the enemy farther.

### Step B2 — Service numbers, one meal question, one meal a visit (M)
**Files:** new `engine/meals.py`; `service_prices.py`, `service_admission.py`, `building_services.py`, `building_arrival.py`, `content/repository.py`, `content/matrix_settings.py`, item rows.
**Change:**
- Rows per service: `data/content/world/service_rows.yaml`, `{id: inn_meal, price: 5, hunger_relief: 60.0}`, in the catalog fingerprint, checked at load. `EAT_PRICE_GOLD` and `INN_MEAL_HUNGER` go; admission and charge read the row. The bed's price can join later.
- `meals.py`: one pure `meal_offer(state, body, target, what, taken)` for bag, corpse and inn. It returns an offer (items used up, typed effects, price, source and transfer kind) or a typed reason. Taboos, diet, `keeps_coin`, reach: as today. The one-tick path calls it.
- `grass_cover`, `wild_berries`, `raw_meat`, `travel_ration` name `eat`; food without a `consume` row stops the load. The `eat` row, its sort and `ROWS_THE_CODE_NAMES` (the inn meal has no item) come in here.
- **One meal a visit.** The inn offer also carries the end of the visit as a typed strategic effect, when the body's current hunger project stands at this inn (`_end_project`, `building_arrival.py:28`). It lands with coin and food or not at all. Eating again then needs a new hunger project, won in the ordinary goal comparison (`EatScorer`). No new number: `hunger_need_floor` stays the one line of both. Corpses and carried food are no visits: each unit is its own choice.
- The old lines 50, 60 and 80 (`routine.py:28`, `intake.py:58`, `work_queue.py:133`) set urgency and queue order, and start no meal. Say so in the ticket; move nothing.

**Verify:** new `test_meals.py`; `test_service_admission.py`, `test_building_services_executor_parity.py`; new: hunger 83 and 10 coins buys one meal and the project is completed at 23; coin short at the end, project not completed.

### Step B3 — All three meals take time (L, one commit)
**Files:** `body_actions.py`, `act_table.py`, `action_router.py`, `core_actions.py`, `tactical.py`, `tactical_rest.py`, `building_arrival.py`, `busy.py`, `conservation.py`, `core/lodging_rules.py`, `engine/lodging.py`, `ai/goals/food_observation.py`, `danger_reports.py`.
**Change:** all three ways at once, because EAT is one name.
- EAT joins the table, `consume` joins `_SORTS`. Its functions ask for an offer and never say "meal"; `meals.py` supplies it, so a potion can come later. `_Thing` gets a reach (corpse 2.0, else 1.0).
- The request names the item or the building. Food in the bag still goes before an inn meal, decided when the request is made. **One body has one record and one request, so carried food and an inn meal can no longer fall in one tick;** one test holds it. An old task without an item reads as food in the bag.
- All three bar costs go. SOURCE_MISSING, SOURCE_DEPLETED, INSUFFICIENT_GOLD and the `ServiceRefusal` record stay, now written by the start and the end. Closed inn: coin kept, its own reason; the next decision ends the visit WAY_CLOSED as today (`building_arrival.py:56`).
- While a `consume` row runs, the brain's meal option is the running request itself, exempt from the blows filter, and its win leaves the task alone. Else other food at hand would stop it.
- `_held_task_ignores` (`danger_reports.py:376`) says yes for any running action; it must spare EAT as the table says.
- `gathering()` (`busy.py:31`) goes by target sort, so an eater at a corpse would count. Exclude `consume`; the caller passes the sort, as `core` reads no content.
- `hunger_corpse_target` (`food_observation.py:99`) reads the running record too.
- **Lodger:** `keeps_lodging` reads the task, which is empty during an action. `_is_leaving`, `suppress_stayer_movement` (`engine/lodging.py`) and `is_lodged_stayer` also count a running `consume` row and the tick it is cleared. So the end or stop of a meal alone puts nobody out; the next decision does.
- **Two eaters, one corpse:** earlier start, then lower id. Two units feed both: `_corpse_food_result` reads `corpses_pending` as `_corpse_result` does, and does not lock. One unit: the later body's target is gone and it is woken. Loot and food share `taken`.
- Other writers of bag and purse (loot, theft, sale, wages, fees) use the same resolver: gone means refused. Transaction id: `eat:{body}:{target}:{since_tick}`.

**Do NOT touch:** decay, hunger amounts, starvation, sleep and bed costs.
**Verify:** new: each way at start, end, stop; no second payment; two eaters, one and two units; eater plus looter; lodger with carried food and with an inn meal; running meal kept without a project, all three ways; berries carried at an inn, only one of the two meals in any tick; two berries 40 ticks; bar 0 eats.

### Step B4 — `last_meal_tick` goes (S) 
No game rule reads `BiologicalComponent.last_meal_tick`; the starvation record keeps its own (`observability/starvation_record.py:153, 240`). If removed: `core/state.py:136, 148`, `core/update_models/body.py`, `engine/patches.py:144`, `core/builder.py`, the writers in `meals.py`, `tools/rpg_measure/replay_reader.py` and `subject_trace_spy.py`, a checkpoint rule so old saves load, docs `survival-needs.md` and `entities.md`. The digest moves for every body, so it is its own commit. If kept: `meals.py` stamps all three ways, one line.
**Verify:** an old checkpoint loads; or an inn meal stamps its last tick.

### Step B5 — Proof, report, docs (M)
**Files:** new `tests/mechanic_scenarios/test_a_meal_takes_time.py`, daily-report tools, docs, parity.
**Verify:** scenes, `tests/simulation_quality`, `tests/architecture`.

### Acceptance, B
| AC | Steps | Test |
|---|---|---|
| a. Effect only after the last tick; a hard hit stops it | B3 | Scenes B1, B2 |
| b. Length, price, relief are values; a changed row changes the game; a wrong value stops the load | B2, B3 | `test_the_game_follows_a_changed_action_row.py` (20 to 30; price 5 to 7); `test_action_rows.py` |
| c. Watch, SimQ coverage and design-fit lines in the PR body (A too) | A3, B5 | PR body lint |
| d. A very hungry body finishes; a stopped meal leaves the food | B3 | Scene B1 at hunger 95 and its control |
| e. All four inn door tiles held under 10% of the day | B1, B3, B5 | `daily_report_town.py:95`, before and after |
| f. One inn meal a visit; another only by a new choice (raider ticket); per-day hunger rows before merge | B2, B5 | Scene B4; report |
| g. Never two meals in one tick | B3 | Scene B4 |
| h. `last_meal_tick` removed, or stamped by every meal | B4 | B4 test |

**Scenes B:**
1. A hungry person and a wolf, each at a corpse: hunger falls only on the last tick. Control: a hard hit at half-time; hunger not lowered, food still there.
2. A person at an inn: coin and hunger change on the same tick. Control: the inn closes meanwhile; coin kept, reason recorded.
3. Person and wolf with an enemy striking: no meal begins. Control: enemy dead, both eat.
4. A goblin raider and a townsman at an inn, hunger 83, coin for two meals, the raider with berries too: no tick with two meals, and the visit ends after the inn meal. Control: starting hunger so high that the goal is chosen again; a second visit, a second meal.

**Will need new numbers** (rework to the row's ticks, never drop):
- `tests/unit/engine/`: `test_carcass_and_meat`, `test_free_meal_removed`, `test_own_land`, `test_eat_carried_before_travel`, `test_admission_includes_keeps_coin`, `test_biological_needs`, `test_earn_shift`, `test_loot_respects_the_food_taboos`, `test_lodging*`, `test_meals_through_the_pass`.
- Other units: `test_held_eat_failure_ends_task`, `test_building_services_land_with_their_action`, `test_service_refusal_blocker`, `test_cause_record`, `test_resolver_every_accepted_result_balances`; the two `tuning_literal_*.yaml` lists.
- Scenes: `test_a_hungry_body_eats_food_in_reach`, `test_act_proposal_services_once_through_the_real_tick`, `test_a_carcass_eaten_on_its_decay_tick_leaves_on_time`, `test_goods_received_and_given_on_one_tick`, `test_the_heir_gets_what_the_dying_body_still_holds`, `test_a_refused_visit_ends_and_the_body_goes_elsewhere`, `test_a_broke_hungry_worker_earns_and_then_eats`.

**Docs:** Bible 01, 03, 04; parity `town_resource.yaml`, `strategic_cognition.yaml`. Divergence: 2.381, amending 2.266.
**Report:** meals a day; inn meals within 20 ticks of the last (23 in the last run); ticks with two meals (139). Add no event.
**Watch:** meals a day, starved, wages, sales, all four door tiles held. **Wrong if:** a body begins and stops the same act three times in a row, a tick holds two meals of one body, or starvation rises.

## The designer's four check points
1. **Dying over the plate:** rare; at most 1 HP a meal up to 300 max HP, and it is no hit.
2. and 3. **Danger:** step B1.
4. **`ShopService.buy_item`:** a second, immediate way to buy (`engine/intent/action_intent.py`); part 2.

## Dependency Map
A1 > A2 > A3 > merge > B1, B2 > B3 > B4 > B5. The game works after every step. Not beside part 2 or other changes to arrivals.

## Scope Guards
Not here: trade, work, sleep and bed costs, potion, eating inside, inn stock, bids, taboos, `buy_item`, progression `EQUIP_ITEM`, door waiting, a new saved field. If one seems needed, ask rpg-planner.

## Anti-Drift Notes
- The task is empty while an act runs: grep every reader of `"EAT"`, `"EQUIP"`, `corpse_id`.
- Coin, food and slots move only in the end step.
- Review checks head start, lodger and payment hardest.

## Settled (rpg-designer and rpg-planner, 2027-01-02)
The steps hold the answers on two eaters, lodger, rounding (armour 19, weapon 5 at agility 10), missing rows and the running meal. Also:
- "The inn runs out" means closed or not working.
- Write down the limits of `under_blows`: it ignores a skill's longer range and a wall between. If acts begin and stop three times in a row, look there first.
- Inn doors at 10%: a follow-up ticket (eat inside), unless starvation also rises; then it belongs to B.

- Carry-on without a project bids the floor (20; 35 with the head start): accepted.
- `last_meal_tick` goes, in B; the measuring tools read the meal event instead, in the same change.
- After each meal the body asks the normal question "am I hungry enough to begin?" again. A new meal at 24 is fine if that question says yes; no number moves, no rule for inns.
- Delivery A has its own ticket. Divergences: A 2.369, B 2.381.
- No SimQ anchor sample before a PR (#1093 8052302838); the SimQ coverage line stays.

## Rulings after delivery A was built (rpg-planner, 2027-01-02)
Delivery A is built; where the shared design above and the code differ, the code is right. They win over the steps' text:
1. **Taken coin (B3).** `_corpse_offered` sets a corpse's coin to 0 once anyone took goods from it. An eater takes no coin, so a looter after it would find a corpse that holds only coin empty. Taken coin is recorded for itself beside the taken goods.
2. **A start that is refused says why (B3).** `_Thing.reason` is counted only when an act stops. A closed inn needs it when a meal would begin too.
3. **What an act is about (B3).** The empty default for `what` in `requested_action` becomes a hook of the sort.
4. **Let go for a report (B3).** Whether a danger report may pull a body off an act is read from the running record, as a value of its action row, since several acts may share the sort `consume`. The request table and the row may not both say it: one of them is made from the other.
5. **Harmful land.** Meals of the hunger goal carry no `harmful_land`: the price of the land is in the choice of the place, and a refusal at the spot would repeat. Only the bag in passing (`food_at_hand`), which no goal has priced, asks it, with an exception for a starving body.
6. **Resting and sleep changed on main** (#1558: a body that gets up still tired goes back to its bed, a sleeper keeps its goal) after this plan was written: read the resting and lodging code again before B3.
7. The stale text at the head of `engine/starvation.py` is brought into line with the code where a step touches it.
8. **One meal question.** `meals.py` is the only place that says whether food can be eaten, what it takes and what it gives. A place that works that out for itself (bag, corpse, inn, admission, the brain's "food at hand") asks it.
