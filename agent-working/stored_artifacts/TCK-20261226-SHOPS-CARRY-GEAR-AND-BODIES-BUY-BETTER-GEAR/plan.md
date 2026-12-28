---
status: historical
layer: economy
authority: P2
audience: agent
ticket_id: TCK-20261226-SHOPS-CARRY-GEAR-AND-BODIES-BUY-BETTER-GEAR
artifact_type: plan
phase: done
date: 2026-12-28
tags: [cognition]
---

# Plan v2: a body gets better gear; first way: buy (TCK-20261226-SHOPS-CARRY-GEAR-AND-BODIES-BUY-BETTER-GEAR, P1, #1093 8086210617)
rpg-planner's rulings applied. Read: main 3377b9ea76, search-b e990d51f7c (errand form; built before #1423), quests-are-pursued 7d5e0755e4. Nothing run.

## Order
1. Design-fit check (done: FITS WITH NOTES, section below). 2. Code once on main: #1424, quests PR 1 and 2, and search PR B (branch rpg-a-curious-body-searches-the-unknown; it defines the act form used here).
Commit 1 and `engine/shop_purchase` may be written now.

## Approved with design-fit notes
Plan approved with these, no new round. architecture-reviewer, design-fit, read at f2c2ffa19: FITS WITH NOTES (put this line in the PR body as `Design-fit`).
1. The offer is looked up by (project kind, act), not by act alone; `resting()` also filters on project kind. The shop, purse and reserve gates sit in buy's own offer. `serves` is optional in an option row.
2. `ErrandReads.offer(state, body, project, objective) -> bool`. A new way adds a table row, never a field. The offer and the door task of a way are ONE engine row; the reach step looks the row up instead of testing `errand_act == BUY`.
3. The transaction id is read in `on_the_way`, not `at_place` (the strategic pass does not run every tick). `at_place` keeps only "a pick exists" / REFUSED. Tests: bought then displaced ends ARRIVED; a second pick at the door before that pass is refused without harm.
4. ActionRouter must not call `src.town`: `engine/shop_purchase.plan_purchase`, like `shop_sale.plan_sale`, is the one builder (ShopService.buy_item delegates to it) and returns a typed reason. A BUY task ends on any failure (a row in `_ENDS_HELD_REASONS_BY_ACTION`, pipeline_phases/actions.py). Explicit BUY branches in `service_building` and `service_delta` (today other actions fall through to sale). The sign's `serves` changes for every shop: list the pins that move.
5. Gate order: slots, coin trait, spendable purse, known shop, price, then wear score. A public iterator on ItemRegistry.
6. "A too dear item raises coin wanted" (ticket scope 3 and first acceptance row) is amended out into TCK-20261226-A-WISH-FOR-BETTER-GEAR-RAISES-HOW-MUCH-A-BODY-WANTS-COIN (rpg-planner files it). It needs NO stored price (reserve in coin_wanted = meals + base price of the cheapest item beating what the body has); keep the finder callable for it.
Also: count REFUSED ends in the kernel scene.

## Design
- GoalKind GEAR = "get better gear". Its ways are option rows in `data/content/strategy/gear_settings.yaml`, as curiosity's: id, act, places, serves, bid_base, bid_per_gain, bid_cap.
  Only row now: id/act `buy`, serves BUY (SERVICE_KINDS gains BUY = {shop}; `serves` is optional in a row). Craft and loot are later rows.
- Scorer (ai/goals/gear_scorer.py) and goal name no buying: each (project kind, act) maps to one engine row holding the way's offer and door task, outside the scorer (buy's offer: engine/gear_offer.py). Held record keeps its place, as curiosity's.
- Act, in search B's form: `ErrandActSpec(present=_place_known, at_place=_buy, on_the_way=_bought, moving=False, marks_cells=False)` in `ERRAND_ACTS`; value `ErrandAct.BUY`.
  at_place must read the offer (price is engine code; errand.py sits below it): generalise the injected `ground` argument to one `ErrandReads(ground, offer)`, `offer(state, body, project, objective) -> bool`, passed to the act's reads.
- Gear a candidate must beat: per slot, the better of worn and carried (best_wear's `_wear_score`, reach loss, wear_min_gain). "Carried" added to ruling a so an unworn item is not bought twice.
  core/equipment: factor best_wear's gain list to take candidate item ids (bag, catalog or shop stock); best_wear unchanged.

## Bid (common knowledge of prices, never of stock; the ticket says so)
Body has equipment_slots, knows a shop, place not resting, way not refused, and SOME catalog weapon/armour beats what it has at base price <= purse - reserve.
Base price = catalog base_value x buy factor 1.2, region/building/reputation = 1. Bid = min(40, bid_base + bid_per_gain x best gain); first values 20 and 1.0, unmeasured.
An item no shop stocks can draw a walk: REFUSED, rest. Intended (no stock knowledge).

## Reserve and admission
- Reserve = the quests' one: quest_reserve_meals (4) x EAT_PRICE_GOLD (5) = 20. One accessor in src/economy read by quest_offer and here; no second number. Name stays `quest_*` (rename not in scope).
- Offer gate order: slots, coin trait, spendable purse, known shop, price, then wear score.
- One admission function: `engine/serves.serves(state, body, place)` (coin trait + controller not hostile). Scorer passes the known place (its position), door passes the building.

## Door and "just bought"
- Arrived (tactical_objective reach step looks up the way's engine row by (project kind, act); the target "building:N" resolves to no building_id today): pick = best gain among STOCK items the body can carry, actual shop price
  after reputation <= purse - reserve; ties gain, price, item id. A pick: task `{"action": "BUY", "target_id": shop, "item_id", "transaction_id"}`.
- ActionRouter routes BUY -> engine/shop_purchase.plan_purchase -> SHOP_BUY (never src.town); BUY joins the survival list in pipeline_phases/actions.py (no readiness wait; the task empties on success and ends on any failure, `_ENDS_HELD_REASONS_BY_ACTION`). Explicit BUY branches in service_building and service_delta. The act itself issues nothing.
- transaction_id = `errand_buy:{body id}:{project id}`. Read: `id in state.processed_transaction_ids` (existing, durable, appended only for an ACCEPTED transfer, never pruned; conservation.py:401, apply.py:387).
  Accepted in tick T's resource_transactions; visible to the strategic pass in tick T+1 (it reads the start-of-tick state). An item from any earlier errand or loot has no such id, so cannot read ARRIVED.
  Task outcome is NOT proof (SUCCESS is written before the transfer is judged, and the payload is emptied).
- on_the_way: id present -> ARRIVED. at_place: a pick exists -> None; else REFUSED. A refused transfer adds no id and is re-judged next tick.
- One item per visit: the resolver refuses a second transfer with the same id. The WorkerPacket does not carry processed ids, so the door never reads them.
- Rest: shared rest_ticks (2400) through `resting(body, "buy", place)`, which also filters on project kind.

## Commit 1 (own commit)
buy_item and sell_item take the shop building; both use one helper `shop_at(state, body)` (functional shop within 2, nearest then id) for callers with none (ActionIntent BUY_ITEM passes payload building else helper).
Test: two shops, the body at the second: stock, coin and price move at that one. Update test_true_map_place_lookups allowlist and the three test callers.

## Data
Shop stock (buildings.yaml, only `shop`): rusted_sword 2, iron_sword 1, leather_armor 2, basic_bow 1, wooden_staff 1. Regenerate resolved compile_contexts.

## Durable state / design-fit
NO new durable field, no stored price, no new record. New: GoalKind and ErrandAct values, the BUY action, a new reader of processed_transaction_ids, the ErrandReads seam -> design-fit still triggers.

## Limits (put in ticket and docs)
Stock is never restocked except by what bodies sell (SHOP_SELL, which may then be resold). No stock memory: a sold-out shop is revisited after each rest. Purses are not refilled by this.
At reserve 20: hero 100 can buy leather, bow, sword or staff, not iron sword (96); mage 60 similar; ranger 40 <= 20 spendable (rusted, staff, bow); guard 20, raiders 5: nothing.
A raider with the coin trait and 32+ coin is served where no hostile faction controls the shop's region (the admission rule as it is).
Price-wish ("coin wanted rises") is TCK-20261226-A-WISH-FOR-BETTER-GEAR-RAISES-HOW-MUCH-A-BODY-WANTS-COIN, not started.

## Files
gear_scorer, gear_offer, shop_purchase, gear settings + schema/loader, strategic enums + goal registry, errand.py, intelligence.py (reads), tactical_objective, action_router, actions.py, action_intent,
town/shop.py, core/equipment, building_services SERVICE_KINDS, checkpoint/matrix rows as the schema tests ask, goal_classes.json, docs ch.03/ch.04, divergence, mechanisms.

## Tests
Unit: offer (better / too dear / not stocked / worse / reach loss / carried better / tie / reserve); bid cap and growth; admission same for both; at_place two answers, on_the_way ARRIVED; an older equal item does not end ARRIVED; bought then displaced = ARRIVED; second door pick before the pass refused without harm.
Real kernel, default flags, two body kinds: knows shop + coin -> one buy, ARRIVED, wears; coin under price + reserve -> no walk; knows no shop -> no walk; sold out -> REFUSED, rests; two bodies one item -> one OUT_OF_STOCK.
Coin and items conserved. Count REFUSED ends in the kernel scene. S10: whole unit, integration, mechanic_scenarios, tools + @slow of touched dirs. Gate digests, catalog fingerprint, SimQ anchors may move.

## Deviations
Every rule approved after the design-fit review (read at f2c2ffa19: FITS WITH NOTES):
1. The injected reads are `ErrandWorld.offer`, not a new `ErrandReads` (rpg-planner; search B's form reached main first).
2. The goal and settings value is `better_gear`, not "get better gear" (rpg-planner).
3. `goal:better_gear` is classed `work` in `tools/rpg_measure/goal_classes.json` (rpg-planner).
4. The reserve is main's `engine.coin_reserve` (the quests' `coin_reserve_meals` in the coin settings), not a new accessor in `src/economy`.
5. Two pins re-set: a shop now starts with gear, and its sign serves `BUY` and `SELL` (rpg-planner).
6. Events (rpg-planner, #1093 8111058491): `gear_errand_started` and `gear_errand_ended`; `shop_transaction` of a buy names the item and the coin paid, taken from the body's inventory change of the tick. No field is added to a saved record.
7. The reach step's node and errand-door branches are helpers, to stay within the complexity limit; no rule changes.
8. The gear search ignores a shop's refusal of the body's trade: a shop that would not buy from a body is still offered for buying (rpg-planner).
9. The shop price factors are data in the coin settings, no longer constants in `src` (rpg-planner).
10. A shop buys only what its shelves hold: split into its own ticket, `TCK-20261228-A-FULL-SHOP-PAYS-FOR-GOODS-THAT-THEN-VANISH` (rpg-planner).
