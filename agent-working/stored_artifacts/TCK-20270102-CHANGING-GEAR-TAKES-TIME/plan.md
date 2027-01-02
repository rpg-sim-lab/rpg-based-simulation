---
status: historical
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20270102-CHANGING-GEAR-TAKES-TIME
artifact_type: plan
tags: []
---
# Implementation Plan — TCK-20270102-CHANGING-GEAR-TAKES-TIME

This is delivery A of two; delivery B is TCK-20261229-EATING-GEAR-AND-POTIONS-TAKE-TIME, which holds its own steps.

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

# Delivery A — Changing gear takes time

Rows, in `data/content/actions/action_rows.yaml`; `put_on_armour` is the same with `ticks: 20`:
```yaml
- {id: put_on_weapon, sort: wear, ticks: 5, quicker_with: agility, stamina_per_tick: 0.0, bar: waits, hit_share: 0.05, hit_points: 10.0, when_stopped: lost, not_begun: [under_blows]}
```

### Step A1 — Act table and head start (M)
**Files:** `core/act_table.py`, `action_record.py`, `busy.py`, `decision_bids.py`; `engine/decision/decide.py`, `tactical.py`, `danger_reports.py`, `scheduler.py`, `action_router.py`, `pipeline_phases/actions.py`, `body_actions.py`.
**Change:** the table with the three acts of today, the generated lists, the head start rule. Only the scheduler gate grows, by WORK and REPAIR.
**Do NOT touch:** bids, weights, the floor; the scheduler's INTERACT wake rule (line 107).
**Verify:** new `test_act_table.py` (each list, written out); `decision/test_switch.py`, `test_body_actions.py`, `test_mend_action.py`; new: a shift, a harvest and a repair without a project keep the head start; with one, only one proposal gets it.

### Step A2 — One staged update, goods, reasons, stamina (M)
**Files:** `body_actions.py`, `conservation.py`, `action_apply.py`, `declarations.py`.
**Change:** the last five parts of "Shared design". Writers of a corpse in a tick: looting, eating, decay. A second looter now gets what the first left.
**Verify:** new: two looters, nothing made or lost; a smith closes, its own reason; an intent with two effects lands both; a table test listing the stamina answer of **every** catalog row, which fails when one is missing. `test_stamina_return.py` unchanged.

### Step A3 — Gear (M)
**Files:** `content/action_schema.py`, `action_checks.py`, `schema.py` (wording of `used_by_action`), `data/content/world/items.yaml`, rows, `wear.py`, `tactical_rest.py`, `action_router.py`, `body_actions.py`, docs, report.
**Change:**
- Sort `wear`, one `_SORTS` entry, EQUIP in the table; the request names the item in `what`. `wear_update` and its bar cost go.
- One question in `wear.py`: is **this** item in the bag and still worth wearing (`EquipmentService.wear_gains`, `wear_min_gain`)? Asked by the brain, the start and the end.
- Every weapon names `put_on_weapon`, every other wearable `put_on_armour`. A wearable without a `wear` row stops the load; one added by hand to a registry raises when its row is asked for.
- Other writers of the slot that tick: blows and mending (durability only), `take_off_what_left`. An item sold in the same tick is not put on, because apply checks the bag (`engine/patches.py:502`): keep `EquipmentUpdate.wear`, never `slot_updates`.
- An old saved EQUIP task has no `what`: read it as `wear_choice` now.

**Do NOT touch:** `auto_equip` (no caller); progression `EQUIP_ITEM` (flag default OFF, a future ticket); the door rule (B).

### Acceptance, A
| AC | Steps | Test |
|---|---|---|
| Worn only after the last tick; a hard hit stops it | A3 | Scene A1 |
| None begins under blows | A3 | Scene A2 |
| Lengths and attribute are values; a wrong value stops the load | A3 | `test_the_game_follows_a_changed_action_row.py` (armour 20 to 30; agility removed); `test_action_rows.py` |
| The bar is neither needed nor emptied | A1, A3 | `test_wear.py`: bar 0 begins, bar unchanged |
| The running act is held, for every sort | A1 | A1 tests |

**Scenes A** (real kernel, default flags, `tests/helpers/scenario.py`; template `test_a_body_mends_its_worn_gear.py`; a guard and an adventurer; ticks from the rows):
1. Each puts on better gear: on after the last tick, not before. Control: struck hard before the end, the old one still worn, the new one in the bag.
2. An enemy strikes the body: it does not begin. Control: enemy dead, it does.

**Will need new numbers:** `test_wear.py`, `test_body_actions.py`, `test_idle_body_steps_off_the_door.py`, tests that build wearables by hand.
**Docs:** Bible 01, 02 (bar, stamina), 04 (head start); `docs/core/state.md`, `content_usage_matrix.md`; parity `substrate.yaml`, `strategic_cognition.yaml`. Divergence: 2.369.
**Report:** long stands of bodies without needs (undead) in a line of their own (step A3); the same act begun and stopped three times in a row, from `action_stopped`.
**Watch:** gear put on a day, wages, sales, fights lost. **Wrong if:** a body begins and stops the same act three times in a row, or more bodies fight in worse gear than they carry.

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
