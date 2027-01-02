---
status: active
layer: economy
authority: P1
audience: agent
ticket_id: TCK-20261229-CRAFT-AND-REPAIR-TAKE-TIME
artifact_type: investigation
date: 2027-01-01
tags: []
---

# Investigation

Read in the source on 2027-01-01 (main e05455a2b7); nothing was run. The arithmetic is from data values.

## Short answer
No body in a shipped world crafts or repairs today. Craft is wired but always refused, because no body knows a recipe. Repair exists as an action of a body, but nothing in the game asks for it. So this ticket gives time to two actions that no body does yet: a daily world will not change until something asks for them.

## Every craft path
| Path | Who starts it | State |
|---|---|---|
| `src/engine/blacksmith.py` (phase `blacksmith`, `src/engine/pipeline.py:194`) | a body with `identity.craft_target` beside a tile of `building_tiles`; its own table of 14 recipes | dead: only a certification scenario writes `craft_target` (`src/certification/scenarios.py:483`), and compiled worlds have no `building_tiles` |
| `REQUEST_CRAFT` in `src/engine/intent/action_intent.py` (requirements about lines 108-122, effect about 252-282) | the adventure planner: `src/ai/goals/adventure_scorer.py`, then ACQUIRE_ITEM (`mapper.py:34`, `resolver.py:55`), then `tactical_objective.py:202-215` | live code, always refused: requirement `recipe_known` |
| `BLACKSMITH_CRAFT` in `src/domains/progression/resolver.py` | the progression phase | dead: `ENABLE_PROGRESSION_EVOLUTION` is OFF (`feature_flags.py:53`), and no handler takes this work kind |

Nobody knows a recipe: no content gives starting recipes, and the two writers of `recipes_learned` are the dead `blacksmith.py:167` and `core_actions.py:491`, which writes skill ids.

What `REQUEST_CRAFT` does when it is allowed:
- Materials leave the bag and the item enters it in one transfer, `source_kind="CRAFTING"`, settled whole or not at all in `src/core/conservation.py:487` (refusals: INVENTORY_FULL, INSUFFICIENT_GOLD, INSUFFICIENT_RESOURCES).
- It asks for no building and no nearness. A body with a recipe and materials would craft anywhere.
- It names no payee for the gold (TCK-20261119-RECRUIT-CHEST-AND-CRAFTING-COSTS-DEBIT-THE-PAYER-WITH-NO-PAYEE).
- Events are read from the transfer: `src/observability/extraction/economy.py:97`, `src/observability/shapers/economy.py:63`.

Data: 25 recipes in `data/content/world/recipes.yaml` (outputs, ingredients, required_service, gold_cost; no length). A service lists its recipes in `data/content/world/services.yaml`.

## Repair
- The action: `ActionRouter` "REPAIR" (`src/engine/domain/action_router.py:144`), then `CoreActions.execute_repair` (`core_actions.py:660-676`), then `src/engine/repair.py`.
- At a smith in reach: one paid transfer to the smith's purse. Away from one: one `repair_kit` is used up. With neither: nothing. This is rule ME-S24 (`docs/world_rules/scenarios/material-economy-batch-08.md:455`).
- It mends every worn slot to 100 in one tick, needs a full bar and empties it. The price, half a coin for each missing point of durability, is a formula in code.
- Nothing asks for it. No goal writes the action REPAIR. `REPAIR_GEAR` is mapped (`action_intent.py:175`) but has no producer. The offer `opp_repair_gear` (`services.py:72-84`, below 50) ends as a walk with no position. Only tests call it (`tests/unit/resource/test_durability_repair.py:107`, `tests/unit/world/test_building_services_land_with_their_action.py:113`).

## Who wears out items
- `src/engine/combat.py:207-224`: a strike takes 1.0 from the attacker's main hand, and 0.5 from the defender's torso, legs and head. An ordinary blow does not wear the victim's armour; that is a filed bug (TCK-20261201-AN-ORDINARY-ATTACK-NEVER-WEARS...).
- At 0 a thing gives nothing (`leveling.py:89`, `blow_settings.py:57`, `equipment.py:276`). A new weapon is used up after 100 strikes.
- This now matters: since #1454 raiders, guards and adventurers carry gear of their role (`inventory_profiles.yaml`, `entity_archetypes.yaml`, `hero_adventurers.yaml`) and put it on. They have no way to mend it. How many reach 0 in a real run was not counted.
- `repair_kit` is in two profiles (merchant pack, blacksmith tools) and the store sells it. The merchant row of the trading hub does not apply its pack.

## The common action record, and what it lacks for this
- The record has a free field `what` (`src/core/action_record.py`), so a recipe id or a slot needs no new saved field.
- The sort is chosen from the target only: a building means paid work (`_sort_at`, `requested_target` in `src/engine/pipeline_phases/body_actions.py`). A craft at a building would be taken for a shift.
- "Is this the same request" compares the target only (`_chose_other`). Two recipes at one smith would be one action.
- A turn carries transfers, price and chest only; a repair also changes durability.
- `ActionRowDefinition.sort` knows take and work (`src/content/action_schema.py`); the swing branch adds strike. `from_target` is allowed for take only.
- `ACTION_REQUESTS` (`src/core/busy.py`) lists INTERACT and WORK.

## Files and overlap
| Branch | Overlap |
|---|---|
| swing (`/mnt/data2/rpg-wt/swing`) | HEAVY for the first step: action_rows.yaml, action_schema.py, actions.py, action_record.py, busy.py, body_actions.py, action_wake.py. None on repair.py, core_actions.py, action_intent.py, action_router.py, conservation.py. |
| creature-strikes | none in code today (founders' traits). Its later part sets what happens when a weapon breaks; repair reads the same durability. |
| origin/rpg-ubuntu-refused-visit | none, if work_shift.py and building_arrival.py are left alone. It plans gear_offer.py, which a repair goal would touch. |

Related and open: TCK-20261226-A-BODY-LEARNS-A-RECIPE-AND-CRAFTS-FOR-SALE (parked; it brings known recipes and the crafting goal), TCK-20261007-SHOP-AND-BLACKSMITH-TOWN-PATHS (the dead phase), TCK-20261226-THE-ADVENTURE-PLANNER-STARTS-TRIPS-IT-CANNOT-FINISH (removes the craft and repair offers).
The epic's order puts eating and gear, then trade and lessons, before this ticket. They would need the same "a request names its row".
