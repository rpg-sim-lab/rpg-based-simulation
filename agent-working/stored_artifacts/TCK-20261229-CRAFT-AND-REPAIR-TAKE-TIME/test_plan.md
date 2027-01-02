---
status: active
layer: economy
authority: P1
audience: agent
ticket_id: TCK-20261229-CRAFT-AND-REPAIR-TAKE-TIME
artifact_type: test_plan
date: 2027-01-01
tags: []
---

# Test plan

Scenes run through the real kernel with default flags (`run_scenario`), two kinds or more, and judge the final state. The bodies are staged: no world body knows a recipe or asks for a repair. Each scene says so.

## Scenes: craft (human and goblin)
1. A body at the workplace with a recipe, materials and coin. One tick before the end: materials and coin still there, no item. After the last tick: item there, materials and exact coin gone. Control: one material missing, and nothing begins.
2. A hard hit in the middle stops it: all materials and coin stay, no item. Control: a small hit does not stop it.
3. The body moves on to another choice halfway: the materials stay.
4. The row alone is changed (half the ticks): the item comes in half the time. A recipe with its own ticks follows its own number.

## Scenes: repair (human and goblin)
5. At a smith with worn gear: durability is unchanged until the last tick, then restored. The price leaves the body once and enters the smith's purse. All coins together are unchanged. Control: an unworn item, and nothing begins.
6. Away from a smith with a kit: the kit is still there one tick before the end and gone after it; no coin moves. Control: no kit, and nothing changes.
7. A hard hit stops it: kit, coin and durability unchanged.
8. The final result: a body with a used-up weapon deals more damage after the repair than its twin without one.

## Scene: three requests at one building
9. A shift, a craft and a repair at the same building each run on their own row. Changing from one to another stops the first; repeating the same request does not start it again.

## Unit tests
- Schema: each wrong value stops the load, and the message names the file and the row.
- The same-request rule: same row, target and `what` go on; each one changed stops it.
- End checks: bag full, coin spent, material gone, building closed, out of reach. Each takes nothing.
- The record with `what` is saved and loaded; an old checkpoint loads; the same seed gives the same hash.
- Deciding and checking do not change the live state.

## Must stay as it is
Gathering, looting and shift scenes, unchanged:
- `tests/mechanic_scenarios/test_gathering_takes_the_rows_ticks.py`
- `tests/mechanic_scenarios/test_a_body_at_work_through_the_kernel.py`
- `tests/mechanic_scenarios/test_a_shift_stopped_halfway_pays_its_part.py`
- `tests/unit/engine/test_body_actions.py`, `tests/unit/content/test_action_rows.py`

## Restated (they expect one tick)
- `tests/integration/economy/test_crafting_live_path.py`
- `tests/unit/domains/adventure/test_craft_upgrade_execution.py`
- `tests/unit/strategic/test_intents.py`
- `tests/unit/resource/test_durability_repair.py`, `test_rewards_repair_and_fees.py`, `test_resource_v2_boundary.py`, `test_resource_intelligence_contract.py`
- `tests/unit/world/test_building_services_land_with_their_action.py`, `tests/unit/social/test_town_contract.py`

Only the waiting changes. The amounts, the payee and the refusals stay as asserted; a test that needs more than that goes to the planner.

## Before the PR
Touched tests, every test that names a changed module, mypy, the code-health gate, `tests/architecture`, `tests/simulation_quality` and the slow files of the economy.

## Watch
Watch: a body at a smith stands still, then its gear is whole. Wrong if: gear is mended at once, coin leaves before the end, or a stopped body lost materials.
SimQ coverage: no scorer sees a craft or repair in progress. The crafted-item event exists; whether a repair needs its own event is settled in step 3.
