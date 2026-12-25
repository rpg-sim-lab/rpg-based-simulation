---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261225-A-BODY-WITH-GOODS-IT-DOES-NOT-NEED-HAS-NO-GOAL-TO-SELL-OR-STORE-THEM
artifact_type: plan
date: 2026-12-25
tags: [cognition, economy]
---

# Plan — a scored goal to sell goods the body does not need (slice 4, selling)

Read from code and text, nothing run. Evidence: `investigation.md`. Tests: `test_plan.md`. No code until the planner's design-fit review.

## Two PRs
1. **What a building buys becomes data; no behaviour change.** A `buys` list of item kinds on the building definition; `shop` gets today's kinds. It replaces the hard-coded item kinds in `spare_quantity` and the four `"shop"` tests (`known_places._refused_at_the_door`, `_earn_door`, `building_arrival._hunger_arrival`, `SERVICE_KINDS["SELL"]`). Keep-counts stay. Proven by unchanged tests and one unit test with a second buyer row.
2. **The goal.** `GoalKind` sell goods, `SellGoodsScorer` in `GoalRegistry`; TownScorer's bag term is deleted in the same PR.

## The goal (PR 2)
- **Gate:** keeps coin; holds spare non-food goods; knows an open buyer of them within leash (`known_places.known_sale_place`, `LeashService.way_in_range`, `destination_open`). Asks nothing about kind.
- **Score, weights in data** (a new one-record family like `guild_settings`): goods worth (item catalog value, never the shop's price or purse), bag fill, coin short for a named spend. Floor 20 applies; the ceiling stays under a pressing hunger pull.
- **Purpose of coin:** one pure function, `coin_purpose(entity, state)`: named spends the body cannot afford now (today a meal and a bed). No record. TCK-20261123-…SELLS-ONLY-FOR-A-PURPOSE uses the same function.
- **Target:** the remembered position of the known place. Never `town_center`, never `nearest_building`, no live building read before the door.
- **Project:** the existing `ProjectState` with one `REACH_LOCATION` objective.
- **Arrival:** `building_arrival_update` gets a branch for this project that runs the existing `SELL` task and `finished_visit`.

## How it ends
| Case | End |
|---|---|
| goods gone, also lost on the way | the goal pass ends the project |
| hostile town or empty purse | the existing door refusal (`refused_tick`), widened from `hunger` projects to this one |
| purse above 0 but below every price, or spent after a part sale | spare goods held and `plan_sale` is None: write the same refusal. Without it the goal is re-adopted at the door every pass (inferred from code) |
| way not open | the scorer skips a suppressed tile; `DESTINATION_GIVEN_UP` as for every project |

A sold-out body writes no refusal. A refusal also hides that shop from the hungry body's sell step for 600 ticks; that step would get no sale there either.

## TownScorer
Remove `len(items)/max_slots * 40`. TOWN_RETURN keeps needs and hit points. No second place adds bag fill. Consequences:
- the full-bag row of `test_a_body_with_goods_and_no_goal_stays_where_it_is.py` (#1365) moves to the new goal;
- a full-bag body that knows no buyer stays put (bound 2; `HarvestScorer` is 0 when full);
- the blocker plan at 368235778 says a full bag is still drawn to town by TOWN_RETURN. That stops being true: the two must be ordered and its row changed.

## Where selling lands today
Only the hunger ladder: `EatScorer` → `_earn_then_buy_step` → arrival `SELL` → `finished_visit`. It is not changed. Adventure's `SELL_LOOT_FOR_GOLD` is emitted by no generator and is not built on.

## Second case by a data row (A.7)
A test-only `buys` row on another building kind, for another item kind, is chosen and sells with no code change. No content building besides `shop` gets a row in this work: a buyer needs a purse.

## Seams (called from another module)
- Existing: `known_sale_place`, `way_in_range`, `destination_open`, `keeps_coin`, `spare_quantity`, `plan_sale`, `finished_visit`.
- New: `buys(building_kind, item_kind)` (read by `plan_sale`, `building_sign`, the door verdict); `sell_settings()`; `coin_purpose(entity, state)`; `goods_a_known_buyer_takes(entity, state)` (one finder for scorer and end check).
- Changed: `_earn_door`, `building_arrival_update`, the completion check in `evaluate_strategic_intent`.

## Durable state
No new record or field. The new `GoalKind` value is saved inside projects: a save holding it will not load after a revert. Design-fit is triggered by the shared buyer row and the cross-domain seams.

## Order
After scored-brain PR 2 (design A.6; it rewrites arrival and held-goal scoring), then rebase. "Go to a known place" and "own land" are the other two slice-4 PRs and are not in this plan.

## For the planner or designer
1. Recommend dropping **store**: `HomeStorageService.transfer_to_home` has no caller, its rule is nearness to the town centre (against bound 2), no known place marks a home store, and slice 4 names selling only.
2. May goods alone pull (planned: yes, a coin purpose adds), or is a purpose required? Required means a fed body that can afford everything keeps its goods for ever.
3. All spare material sells, also what a crafting blocker wants: no typed test for "needs" exists. Accept, or keep the blocker's named item (planned: keep it).
4. Food: the pull does not count it until the purpose ticket lands; the door sale stays as today.
5. No goblin module has a shop; the goblin arm of the scenario stages one in a goblin-held region.
