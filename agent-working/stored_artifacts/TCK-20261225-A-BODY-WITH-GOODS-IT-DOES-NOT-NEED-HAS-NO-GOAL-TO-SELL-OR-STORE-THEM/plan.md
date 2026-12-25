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

Version 2, after `design_fit_review.md` (COUPLED). Read from code and text, nothing run. Evidence: `investigation.md`. Tests: `test_plan.md`. No code until the design-fit review passes. Store is left out: `HomeStorageService.transfer_to_home` has no caller, its rule is nearness to the town centre, and no known place marks a home store.

## Order
1. The blocker plan (material PR) lands first: its full-bag blocker still bids 80 for the town centre.
2. TCK-20261101-SERVICE-KINDS-NAMES-A-BUILDING-KIND-NO-CONTENT-DECLARES: each building declares `serves` (designer ruling), `SERVICE_KINDS` derived from it. It owns `serves`; this work does not add a second owner.
3. Scored-brain PR 2 (design A.6), then the re-check list below.
4. PR 1, then PR 2 of this plan.

Selling only; no stub for storing (ruled 12-25). Watch (ruled 12-25): selling and faster gathering never land on the same day; selling goes first if both are ready.

## PR 1 — what a building accepts is data; no behaviour change
"Spare" and "bought" stay two facts. `spare_quantity` keeps the kinds, keep-counts and the food surplus rule and stays the one owner of what a body can spare. A new `buys` list on the building definition only says what a building accepts. A sale needs both.
- `shop` row: consumable, material, weapon, armor. Food is consumable and spare past one meal, so it still sells. A potion is consumable, accepted, but never spare. One test row for each.
- `buys` is a catalog read by building kind: no building state field, no hash move.
- `plan_sale` filters by `buys` itself, so the sale and the door verdict cannot disagree (`building_services` and `building_arrival` both call it). Test: the shop refuses a stack, the verdict says so and `plan_sale` does not take it.
- **Ruled 12-25:** `buys` is the single source: a building serves SELL exactly when its `buys` row is not empty, and SELL written by hand in `serves` is refused at load.
- Readers: `building_services`, `known_places` (three places), `building_arrival`, `live_record_route._earn_objective`. Not built on: `town/shop.py` `ShopService.sell_item` and the flag-off `SELL_LOOT` in the progression resolver.

## PR 2 — the goal
New `GoalKind`, `SellGoodsScorer` in `GoalRegistry`, a `goals` row in `activity_settings.yaml` (as harvesting: active 1.0, rest 0.2), TownScorer's bag term deleted. Selling scores are data from this first PR (TCK-20261225-GOAL-SCORES-THAT-MEET-A-PLANS-BID-ARE-READ-FROM-DATA).
- **One finder:** `opening_steps.shop_sale_in_reach` becomes goods-aware: its `reachable` filter carries "this `place_kind` buys some of these goods" with the leash. The goal, the hungry body's sell step and `ways.ways_in_reach` call it. The goal passes non-food goods; the hunger ladder passes all spare goods. So no body walks to a nearer shop that does not buy what it holds.
- **Gate:** keeps coin, holds such goods, the finder returns a shop, `destination_open` for its tile with a `TargetPurpose` of this project's kind and the walk's movement mode. No kind name.
- **Score (ruled 12-25):** the pull grows with the worth of the spare goods (item catalog value, never the shop's price or purse) and the fullness of the bag; a small load stays under the floor of 20; goods alone reach at most 40, so a plan (25 to 50) can win. A wish the body cannot afford adds to it. The whole score stays below the pressing hunger line (`ESCALATION_ONSET` 0.6 x 95 = 57, read from its owner), and the load fails otherwise. No known buyer: no goal, no walk. Weights in a new one-record family; first values: worth 25, fill 15 (together 40), coin short 10. Ranking boosts and `ScoreModifierSystem` act after the scorer, so the ranked utilities are tested at hunger 57 with a full bag, by day and in rest hours.
- **Purpose of coin:** `coin_purpose(entity, state)` returns typed spends, each with the amount short (today meal, bed). Not stored. TCK-20261123 can leave the meal out, so it never sells food to buy a meal.
- **Target:** the remembered position of the known place; never `town_center` or `nearest_building`; no live building read before the door.
- **Project:** the existing `ProjectState`, one `REACH_LOCATION` objective. Arrival: a branch in `building_arrival_update` runs the existing `SELL` task and `finished_visit`.

## The door: one sell verdict, and a refusal per service
**Memory change (option a).** Ruled 12-25: two facts, "does not buy now" and "gives no work now", each with its own time in data (both 600 at first); a shop that buys or gives work again clears its own mark at once. `KnownPlace` gets `sale_refused_tick: Optional[int]`. `refused_tick` keeps its name and now means refused for work.
- Writer: `known_places` only (`arrival_refusals` / `with_refusals`). Lifetime: a new required `sale_recheck_ticks` (600) beside `place_recheck_ticks` (600, work) in the perception settings; an arrival that finds the shop would buy clears the sale mark, one that finds it would hire clears the work mark.
- A re-sight carries `sale_refused_tick` over, as it does `refused_tick`. It is the last field of `KnownPlace`, with a `checkpoint_fields` rule of record `KnownPlace`; the pinned field set in `test_checkpoint_group_fields` changes. `refused_tick` gets a new comment and ruling text.
- Readers: `known_sale_place` reads only `sale_refused_tick`; `known_work_place` only `refused_tick`. Work is judged only where work is offered, a sale only where the sign serves SELL.
- Old saves: omitted from the canonical form while None and filled None (a `checkpoint_fields` rule), so the digest of a body with no sale refusal is unchanged. A loaded `refused_tick` closes work only: at most one extra sale visit.
- Not `ServiceRefusal`: its reader files an access blocker after repeated records, its eight slots are shared with EAT and REST refusals, and the service writer owns it.

**Verdict**, on the project's OWN target: it serves the subject, is functional, accepts some of the spare goods, and its purse covers one unit of those. `building_arrival` reads the same function. A failure ends the project as a finished visit and writes `sale_refused_tick`. Spare goods this building never buys write no refusal, and a sold-out body writes none. It applies to the hunger project's SELL step too: today a shop that hires but cannot pay for goods is not refused at all, so this changes that ladder.

| Case | End |
|---|---|
| goods gone, also lost on the way | the goal pass ends the project: no spare goods the target accepts |
| hostile, not functional, purse below one unit (zero included, also with maintenance open) | the verdict |
| purse spent after a part sale | the verdict on the next pass at the door |
| way not open | gate and `DESTINATION_GIVEN_UP` |

With two known buyers, the first unable to pay, the body goes on to the second.

## Never spare (ruled 12-25)
Worn gear and the weapon in use are never spare. It holds today in `shop_sale.spare_quantity`: the last unit of a weapon or armor stack and any item an equipment slot names stay with the owner (an equipped item is the inventory stack). Test: `test_gear_stays_with_its_owner_and_only_the_surplus_sells` in `test_sell_is_a_chosen_act.py`; PR 1 adds an off-hand and armor row to it. No crafting material rule: the only writer of `identity.craft_target` is a certification scenario, so no body in a compiled world has one.

## TownScorer (ruled 12-25)
Only the bag part goes, in the same PR as the goal (PR 2): remove `len(items)/max_slots * 40`; needs and hit points stay. Checked: #1365 added the condition that the town serves the body; the bag part is still there. A full-bag body that knows no buyer stays put. PR 2 updates: the `need_pull` docstring (134.8), `TOWN_RETURN_CEILING` in `test_need_pull`, the "~200" comment in `intelligence.py`, the full-bag row of the #1365 scenario, and the row of the blocker plan that relies on TOWN_RETURN (right until then).

## Second case by a data row (A.7)
A test-only `buys` row on another building kind, for another item kind, is chosen and sells with no code change. No content building besides `shop` gets a row: a buyer needs a purse.

## Seams (called from another module)
- Existing: `known_sale_place` (the goods test rides its `reachable` filter), `way_in_range`, `destination_open` (with the stated purpose), `keeps_coin`, `spare_quantity`, `plan_sale`, `finished_visit`, `shop_sale_in_reach`, the `building_sign` function.
- New: `buys(building_kind, item_kind)`; `sell_settings()`; `coin_purpose`; the sell verdict exported by `known_places`.
- Changed: `plan_sale` (the `buys` filter, PR 1), the re-sight carry-over, `_earn_door`, `_refused_at_the_door` (its docstring "never the goods" no longer holds for a sale), `arrival_refusals`, `with_refusals`, `_open_to_try`, `building_arrival_update`, the completion check in `evaluate_strategic_intent`.

## Durable state
One new field, `KnownPlace.sale_refused_tick` (above). Revert cost: the saved field list of `KnownPlace` changes, so after a revert every save that holds any known place is refused, not only those with the new `GoalKind`. Put this sentence in the PR body. `buys` is content.

## Re-check after scored-brain PR 2
a. Under danger the inn meal leaves `_hunger_arrival`: place the sell branch on the new code.
b. "Carry on" bids the stored score and is an objective step: confirm it carries a SELL at the door, and that a body in danger does not stand selling.
c. The current project keeps a live score that falls as goods go: the visit must not be dropped halfway through a sale.
d. The held-intent router and ACTION_NOT_THE_HELD_INTENT must not refuse SELL.
e. `held_work_is_threatened` and `present_threat` readers used by the work arrival.
f. The `GoalKind` value and saves on revert.
