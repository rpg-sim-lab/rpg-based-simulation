---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261225-A-BODY-WITH-GOODS-IT-DOES-NOT-NEED-HAS-NO-GOAL-TO-SELL-OR-STORE-THEM
artifact_type: test_plan
date: 2026-12-25
tags: [cognition, economy]
---

# Test Plan — TCK-20261225-A-BODY-WITH-GOODS-IT-DOES-NOT-NEED-HAS-NO-GOAL-TO-SELL-OR-STORE-THEM

Written before the design. It covers selling; "store" has no oracle (see investigation). Nothing was run.

## Regression Surface
- unit: `tests/unit/world/test_sell_is_a_chosen_act.py`, `test_every_material_item_sells_as_spare.py`, `test_shop_resolves_through_service_reach.py`, `test_building_services_land_with_their_action.py`; `tests/unit/engine/test_hiring_and_shop_places_are_known_places.py`, `test_known_places_writer.py`, `test_earn_shift.py`, `test_need_pull.py`, `test_true_map_place_lookups_have_an_allowlist.py`; `tests/unit/ai/test_opening_steps.py`, `tests/unit/ai/goals/test_a_town_return_needs_a_town_that_serves_the_body.py`; `tests/unit/strategic/test_expanded_goals.py`, `test_enum_drift.py`, `test_goal_winner_objective_kind.py`, `test_committed_intention_materialization.py`; `tests/unit/observability/test_goal_choice_trace.py`; `tests/unit/core/test_decision_bids.py`
- mechanic scenarios: `test_a_body_with_goods_and_no_goal_stays_where_it_is.py` (the full-bag row must be rewritten to the new goal), `test_a_world_with_no_town_sends_nobody_to_town.py`, `test_only_a_body_a_town_serves_walks_there_for_the_guild.py`, `test_act_proposal_services_once_through_the_real_tick.py`
- integration: `tests/integration/scenarios/test_progression_conversion_scenarios.py`
- architecture: `tests/architecture` (tuning literals, state digest, layer imports); mechanism and catalog pins in `tests/unit/tools`, `tests/visual_assets`, `tests/api` if a src or data file is added

## New Tests Required
Unit, `tests/unit/ai/goals/test_a_sell_goal_needs_goods_and_a_known_buyer.py`:
- scores 0 with no spare goods, with no known buyer, with a refused buyer inside the window, out of leash, coin-less body
- target is the known place's remembered position, also when the live building differs; never `town_center`; a second shop it does not know changes nothing
- ruled 12-25: the score rises with goods worth and bag fill; a small load is under 20; goods alone are at most 40; an unaffordable wish adds to it; the whole score stays under a pressing hunger pull (57); it reads its weights from the settings record; a missing record fails the load
- a test-only buyer row for another building kind and item kind is chosen and sells with no code change (A.7)
- `TownScorer` no longer changes with bag fill

Unit, `tests/unit/engine/test_a_sell_visit_ends.py`: goods gone (also lost on the way); purse 0; purse above 0 but below every price (refusal written, not re-adopted, the control is today's rule); partial sale then purse spent; hostile region; destination given up; a sold-out body does not mark the shop refused; the hungry body's sell step is unchanged.

Architecture: the new scorer is on no true-map allowlist; scoring does not mutate state.

Mechanic scenario, real kernel, default flags: `tests/mechanic_scenarios/test_a_body_with_goods_sells_them_at_a_buyer_it_knows.py`
- arms for a human at a town shop and a goblin at a shop staged in a goblin-held region (no goblin shop exists in content)
- treatment: fed, rested, healthy, bag under half full (so the old bag term cannot explain the walk), knows the shop: walks, sells, coin moves from the purse, goal ends, no further sell project
- control without the goal: same state with the sell scorer unregistered (restore after), no walk, goods kept
- control without knowledge: a shop stands in the world, the body does not know it: no walk, no target written
- poor buyer: purse below one unit: one visit, then no re-adoption within the window
- record per tick: goal, target, goods, gold, purse; count sales made while a hunger goal was held apart from the new goal's sales
- positive control: assert the body really knows (or does not know) the place at tick 0, and no `blocker_inventory_full` or other goal is what moves it

## Proof Plan
| AC | level | proof kind | oracle source | expected effect | selected commands |
|---|---|---|---|---|---|
| AC1 design within six bounds, design-fit if a record is added | architecture guard | review record plus allowlist guard | oracle: unresolved (the design is not written); ticket bounds; cognition_milestone_design A.1 | no new record, or a FIT reply; no true-map lookup | `pytest tests/unit/engine/test_true_map_place_lookups_have_an_allowlist.py tests/architecture -q` |
| AC2 a body with goods and a known buyer sells and stops (two kinds) | mechanic_scenario | behaviour with control | Bible ch03 section 4, EXCH-02; parity TOWN-202 | coin conserved, goods gone, one project ended | `pytest tests/mechanic_scenarios/test_a_body_with_goods_sells_them_at_a_buyer_it_knows.py -q -s` |
| AC2 control without the goal does not | mechanic_scenario | differential | ch04 line 25 (goods alone move nobody) | same tiles, same goods | same command |
| AC2 a body that knows no buyer does not walk | mechanic_scenario | negative | KNOW-05, ch04 line 532; strategic_cognition parity (known places) | no target, no displacement | same command |
| bound 4 ends | unit | invariant | oracle: unresolved for "buyer has no coin" (today's door rule judges the building only) | no re-adoption loop | `pytest tests/unit/engine/test_a_sell_visit_ends.py -q` |
| bound 6 no double count | unit plus scenario | regression | ch04; #1365 | TOWN_RETURN independent of bag fill | `pytest tests/unit/ai/goals tests/mechanic_scenarios/test_a_body_with_goods_and_no_goal_stays_where_it_is.py -q` |
| second case by data row | unit | data-only case | cognition_milestone_design A.7 row 4 | another goods kind sells at another building kind | `pytest tests/unit/ai/goals/test_a_sell_goal_needs_goods_and_a_known_buyer.py -q` |

## Scoped Pytest Commands
- `pytest tests/unit/ai tests/unit/strategic tests/unit/world -q`
- `pytest tests/unit/engine/test_hiring_and_shop_places_are_known_places.py tests/unit/engine/test_known_places_writer.py tests/unit/engine/test_earn_shift.py tests/unit/engine/test_need_pull.py -q`
- `pytest tests/mechanic_scenarios -q`
- `pytest tests/architecture tests/unit/tools -q`
Never `pytest tests/`. Do not run while another seat measures memory on this host.

## Anti-Drift Test Guards
- `test_sell_is_a_chosen_act.py`: standing beside a shop still sells nothing.
- `test_opening_steps.py` and the hiring/shop known-places test: the hunger ladder is unchanged.
- `test_need_pull.py`: a pressing need still outranks every other goal; if the TOWN_RETURN ceiling constant changes, say why.
- State hash pins: moves are expected only for bodies with spare goods or a bag term; name them in the PR.

## Added after the design-fit review (`design_fit_review.md`)
- PR 1: food past one meal still sells at the shop row; a potion is accepted and never spare.
- A shop that cannot pay for goods is refused for sale only: a hungry body still takes its shift. A shop that offers no shift writes no work refusal at a sale visit.
- Purse zero with maintenance open, hostile with a full purse, not functional: each ends the project and writes `sale_refused_tick`.
- Spare goods the building never buys: no refusal.
- Two known buyers, the first cannot pay: the body sells at the second.
- A state saved with no `sale_refused_tick` loads with None and keeps its digest.
- A score cap at or above the pressing hunger line fails the load.
- `coin_purpose` names each spend and its shortfall.
- The hungry body does not walk to a nearer shop that does not buy what it holds.
- A stack the shop does not accept: the verdict says so and `plan_sale` does not take it.
- A re-sight keeps `sale_refused_tick`; the pinned `KnownPlace` field set holds it last.
- Ranked utilities at hunger 57 with a full bag: hunger wins by day and in rest hours.
- Ruled 12-25: SELL written by hand in `serves` is refused at load; a building serves SELL exactly when its `buys` row is not empty.
- Ruled 12-25: each mark lapses after its own time; a buying arrival clears the sale mark only, a hiring arrival the work mark only.
- Ruled 12-25: an off-hand item and worn armor are never sold.
- Ruled 12-25 (PR 2): TOWN_RETURN does not change with bag fill and still rises with needs and low hit points.
