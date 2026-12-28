---
status: active
layer: economy
authority: P1
audience: agent
ticket_id: TCK-20261226-SHOPS-CARRY-GEAR-AND-BODIES-BUY-BETTER-GEAR
phase: open
date: 2026-12-26
tags: [cognition]
---

# TCK-20261226-SHOPS-CARRY-GEAR-AND-BODIES-BUY-BETTER-GEAR

## Title
Shops carry gear, and a body buys better gear

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 9; src M; layers 3

## Request Summary
Shops stock rations, wood and iron ore only. No goal buys anything but food, and the shop is taken as the first one in the list, not the one the body knows. In today's data a shop's purse only falls. Owner decision #1093 8086210617 (2026-12-26): no ambition ships until a body has three really different ways to pursue it. Design: rpg-designer's page "Three ways per aim" (2026-12-26), kept in this ticket's Scope as far as it binds. Code facts were read on b62a4b05f, nothing run.

## Scope
1. The gear goal of the wear ticket gets a second option: a known shop of the right sort. The body sees the stock on arrival; no memory of stock.
2. Shops in start data carry a few weapons and pieces of armour at data prices; what bodies sell to a shop is in its stock.
3. Too dear or not there: the errand ends and that shop is left alone for a day. (The price feeding "coin wanted" moved to TCK-20261226-A-WISH-FOR-BETTER-GEAR-RAISES-HOW-MUCH-A-BODY-WANTS-COIN.)
4. The buy goes to the shop the body stands at.

## Out of Scope
Refilling purses by rule: only sales fill them. Price formulas. Making the errand step (TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF) or copying it. Ambitions and plans. Anything elaborate on experience or levels: the owner reworks the levelling system soon.

## Acceptance Criteria
- [ ] Real kernel, default flags, two kinds or more: a body with coin and a known shop buys and wears the better piece; without enough coin it keeps its coin; the control that knows no shop does not walk.
- [ ] Coin and items are conserved.

## Related Tickets
- TCK-20261226-A-WISH-FOR-BETTER-GEAR-RAISES-HOW-MUCH-A-BODY-WANTS-COIN (the price wish, split off)
- TCK-20261225-A-BODY-WITH-GOODS-IT-DOES-NOT-NEED-HAS-NO-GOAL-TO-SELL-OR-STORE-THEM
- TCK-20261007-SHOP-AND-BLACKSMITH-TOWN-PATHS-NEVER-RAN-IN-A-COMPILED-WORLD

## Related Docs
- docs/plans/systemic_world/cognition_milestone_design.md

## Related Stored Artifacts
None yet.

## Related Code Areas
src/town/shop.py, data/content/

## Assumptions / Open Questions
Values are first values in data; no tuning run.

## Durable state, lifecycle and clocks
See Scope; the plan names every new record.

## Problem
Shops stock rations, wood and iron ore only. No goal buys anything but food, and the shop is taken as the first one in the list, not the one the body knows. In today's data a shop's purse only falls.

## Approach
A `GEAR` errand goal whose ways are data rows (`buy` first); each (kind, act) row holds the scorer's offer and the door task. The door issues one `BUY` with a per-errand transaction id; the errand ends `ARRIVED` when that id is processed. No new durable field. Left out: the price wish, craft and loot ways.

## Revert Path
Revert the pull request; no migration.

## Implementation Notes
Built to plan v2 and its design-fit notes; later rules are under "Deviations" in the stored plan.md. `ErrandWorld.offer` carries the offer to the errand (rpg-planner).
The kept-back coin is main's `engine.coin_reserve` (four inn meals), so a body buys on default data.
Events: `gear_errand_started`, `gear_errand_ended` (bought or given up); a buy's `shop_transaction` names the item and the coin paid; what it replaced is on `item_equipped`.
The resolved files of the 20 worlds with a shop are resolver output (the earlier textual edits of `compile_context.json` were not allowed; the resolver run replaced that footing).
Pins re-set on rpg-planner's ruling: a shop now starts with gear, and its sign serves `BUY` and `SELL`.

## Test Summary
Result: not run (no pytest in this step), 0 failures known from a run; tests written.
Static: code health OK (only report-only duplicate rows), mypy 0 new, import contracts 17 kept, mechanism registry valid.
Mechanism completeness pin 291 left for search B to re-pin; the check reads 290 on dcd7a8d1c9 alone and 290 with this change on top.

## Files Changed
- data/content/strategy/activity_settings.yaml
- docs/mechanics/content_usage_matrix.md
- tools/rpg_measure/goal_classes.json
- tests/unit/engine/test_known_places_writer.py
- tests/unit/worldbuilding/test_first_coin_is_declared_content.py
- agent-working/stored_artifacts/TCK-20261201-A-STILL-BODY-ON-A-NODE-GATHERS-ONE-POINT-A-TICK-WITHOUT-ACTING/investigation.md
- agent-working/stored_artifacts/TCK-20261201-A-STILL-BODY-ON-A-NODE-GATHERS-ONE-POINT-A-TICK-WITHOUT-ACTING/plan.md
- agent-working/stored_artifacts/TCK-20261201-A-STILL-BODY-ON-A-NODE-GATHERS-ONE-POINT-A-TICK-WITHOUT-ACTING/test_plan.md
- agent-working/stored_artifacts/TCK-20261226-A-BODY-PUTS-ON-THE-BETTER-THING-IT-CARRIES/investigation.md
- agent-working/stored_artifacts/TCK-20261226-A-BODY-PUTS-ON-THE-BETTER-THING-IT-CARRIES/plan.md
- agent-working/stored_artifacts/TCK-20261226-A-BODY-PUTS-ON-THE-BETTER-THING-IT-CARRIES/test_plan.md
- agent-working/stored_artifacts/TCK-20261226-A-WALK-ENDS-WITH-THE-GOAL-IT-BELONGS-TO/investigation.md
- agent-working/stored_artifacts/TCK-20261226-A-WALK-ENDS-WITH-THE-GOAL-IT-BELONGS-TO/plan.md
- agent-working/stored_artifacts/TCK-20261226-A-WALK-ENDS-WITH-THE-GOAL-IT-BELONGS-TO/test_plan.md
- agent-working/tickets/done/TCK-20261201-A-STILL-BODY-ON-A-NODE-GATHERS-ONE-POINT-A-TICK-WITHOUT-ACTING.md
- agent-working/tickets/done/TCK-20261226-A-BODY-PUTS-ON-THE-BETTER-THING-IT-CARRIES.md
- agent-working/tickets/done/TCK-20261226-A-WALK-ENDS-WITH-THE-GOAL-IT-BELONGS-TO.md
- agent-working/tickets/inprogress/TCK-20261226-BUY-AND-SELL-USE-THE-SHOP-THE-BODY-STANDS-AT.md
- agent-working/tickets/inprogress/TCK-20261226-SHOPS-CARRY-GEAR-AND-BODIES-BUY-BETTER-GEAR.md
- agent-working/tickets/todos/TCK-20261117-MATERIAL-AND-PARTNER-BLOCKERS-NAME-A-SUBJECT-NOTHING-CAN-MATCH.md
- agent-working/tickets/todos/TCK-20261226-A-BODY-PUTS-ON-THE-BETTER-THING-IT-CARRIES.md
- agent-working/tickets/todos/TCK-20261226-NOTHING-CHOOSES-TO-LOOT-A-GROUND-ITEM-OR-A-CORPSE.md
- agent-working/tickets/todos/TCK-20261226-SHOPS-CARRY-GEAR-AND-BODIES-BUY-BETTER-GEAR.md
- data/content/living/body_models.yaml
- data/content/strategy/gear_settings.yaml
- data/content/world/buildings.yaml
- docs/brainstorm/rpg_feature_atlas.html
- docs/brainstorm/simulation_capabilities.html
- docs/core/items_and_inventory.md
- docs/engine/authoritative_pipeline.md
- docs/engine/known_limitations.md
- docs/guidelines/intentional_divergences.md
- docs/mechanics/01_entity_anatomy.md
- docs/mechanics/03_economic_laws.md
- docs/mechanics/04_strategic_cognition.md
- docs/performance/phase_inventory.json
- docs/performance/phase_inventory.md
- docs/simulation/town_contract.md
- registries/mechanisms.yaml
- src/ai/goals/__init__.py
- src/ai/goals/gear_scorer.py
- src/ai/goals/live_record_route.py
- src/content/gear_settings.py
- src/content/matrix_settings.py
- src/content/repository.py
- src/content/schema.py
- src/content/settings_schema.py
- src/content/wear_fields.py
- src/core/equipment.py
- src/core/items.py
- src/core/navigation_purpose.py
- src/core/reflex_id.py
- src/core/strategic.py
- src/core/update_models/combat.py
- src/engine/access_audit/declarations.py
- src/engine/apply.py
- src/engine/building_services.py
- src/engine/coin_reserve.py
- src/engine/domain/action_router.py
- src/engine/domain/core_actions.py
- src/engine/gear_offer.py
- src/engine/gear_ways.py
- src/engine/patches.py
- src/engine/phase_graph.py
- src/engine/pipeline.py
- src/engine/pipeline_phases/actions.py
- src/engine/pipeline_phases/actor_validity.py
- src/engine/pipeline_phases/interactions.py
- src/engine/pipeline_phases/movement.py
- src/engine/pipeline_phases/trust.py
- src/engine/shop.py
- src/engine/shop_purchase.py
- src/engine/tactical.py
- src/engine/tactical_objective.py
- src/engine/tactical_rest.py
- src/engine/walk_ownership.py
- src/engine/wear.py
- src/strategy/errand.py
- src/systems/economy_systems/market.py
- src/systems/strategic_systems/intelligence.py
- src/town/shop.py
- tests/integration/domains/adventure/test_harvest_to_event.py
- tests/integration/kernel/test_a_node_is_gathered_by_one_held_work.py
- tests/integration/optimization/test_force_full_scan_phase_compliance.py
- tests/mechanic_scenarios/test_a_body_buys_better_gear.py
- tests/mechanic_scenarios/test_a_body_puts_on_the_better_thing_it_carries.py
- tests/mechanic_scenarios/test_a_territorial_body_holds_its_own_land.py
- tests/mechanic_scenarios/test_a_walk_ends_with_its_goal.py
- tests/mechanic_scenarios/test_act_proposal_interaction_once_through_the_real_tick.py
- tests/mechanic_scenarios/test_forage_loop_wild_food.py
- tests/mechanic_scenarios/test_near_wild_is_survivable_deep_wild_is_not.py
- tests/unit/content/test_gear_settings.py
- tests/unit/core/test_interaction_recovery.py
- tests/unit/engine/test_gear_buy_errand.py
- tests/unit/engine/test_gear_offer.py
- tests/unit/engine/test_true_map_place_lookups_have_an_allowlist.py
- tests/unit/engine/test_trust_boundary_act_allowlist.py
- tests/unit/engine/test_walk_ownership.py
- tests/unit/engine/test_wear.py
- tests/unit/kernel/golden/live_signals_v1.json
- tests/unit/tactical/test_objective_pursuit_coverage.py
- tests/unit/tools/test_nightly_batch_metrics.py
- tests/unit/world/test_interaction_system.py
- tests/unit/world/test_shop_resolves_through_service_reach.py
- data/worlds/*/resolved/compile_context.json (20 files)

## Completion Summary
Gear errand, buy way, BUY action and shop gear stock are written. Waiting: the reserve value, test runs, and the rulings above.
