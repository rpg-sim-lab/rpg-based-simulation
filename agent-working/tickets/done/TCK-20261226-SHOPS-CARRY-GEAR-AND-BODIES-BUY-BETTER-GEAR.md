---
status: historical
layer: economy
authority: P1
audience: agent
ticket_id: TCK-20261226-SHOPS-CARRY-GEAR-AND-BODIES-BUY-BETTER-GEAR
phase: done
date: 2026-12-26
tags: [cognition]
---

# TCK-20261226-SHOPS-CARRY-GEAR-AND-BODIES-BUY-BETTER-GEAR

## Title
Shops carry gear, and a body buys better gear

## Status
DONE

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
- [x] Real kernel, default flags, two kinds or more: a body with coin and a known shop buys and wears the better piece; without enough coin it keeps its coin; the control that knows no shop does not walk.
- [x] Coin and items are conserved.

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
Full kit q979 on 8ccd41518: unit 15966 passed, 1 failed (a unit test's shop started over the default shelf limits; its limits are now the content shop's, no assert touched); integration 1494 passed, 1 failed (bravery quartile, which fails on the base too); architecture 409 and SimQ 655 passed; mypy 0 new, import contracts 17 kept.

## Files Changed
- agent-working/stored_artifacts/TCK-20261226-SHOPS-CARRY-GEAR-AND-BODIES-BUY-BETTER-GEAR/investigation.md
- agent-working/stored_artifacts/TCK-20261226-SHOPS-CARRY-GEAR-AND-BODIES-BUY-BETTER-GEAR/plan.md
- agent-working/stored_artifacts/TCK-20261226-SHOPS-CARRY-GEAR-AND-BODIES-BUY-BETTER-GEAR/test_plan.md
- agent-working/tickets/inprogress/TCK-20261226-BUY-AND-SELL-USE-THE-SHOP-THE-BODY-STANDS-AT.md
- agent-working/tickets/inprogress/TCK-20261226-SHOPS-CARRY-GEAR-AND-BODIES-BUY-BETTER-GEAR.md
- agent-working/tickets/inprogress/TCK-20261228-A-FULL-SHOP-PAYS-FOR-GOODS-THAT-THEN-VANISH.md
- agent-working/tickets/todos/TCK-20261226-SHOPS-CARRY-GEAR-AND-BODIES-BUY-BETTER-GEAR.md
- config/simulation_quality/scoring_weights.yaml
- data/content/strategy/activity_settings.yaml
- data/content/strategy/coin_settings.yaml
- data/content/strategy/gear_settings.yaml
- data/content/world/buildings.yaml
- data/worlds/camp_maturity_calibration_pilot/resolved/assembly_report.json
- data/worlds/camp_maturity_calibration_pilot/resolved/compile_context.json
- data/worlds/camp_maturity_calibration_pilot/resolved/provenance_manifest.json
- data/worlds/camp_maturity_calibration_pilot/resolved/validation_report.json
- data/worlds/crowded_frontier/resolved/assembly_report.json
- data/worlds/crowded_frontier/resolved/compile_context.json
- data/worlds/crowded_frontier/resolved/provenance_manifest.json
- data/worlds/frontier_extended/resolved/assembly_report.json
- data/worlds/frontier_extended/resolved/compile_context.json
- data/worlds/frontier_extended/resolved/provenance_manifest.json
- data/worlds/frontier_living_world/resolved/assembly_report.json
- data/worlds/frontier_living_world/resolved/compile_context.json
- data/worlds/frontier_living_world/resolved/provenance_manifest.json
- data/worlds/frontier_marches/resolved/assembly_report.json
- data/worlds/frontier_marches/resolved/compile_context.json
- data/worlds/frontier_marches/resolved/provenance_manifest.json
- data/worlds/generated_frontier_3_42/resolved/assembly_report.json
- data/worlds/generated_frontier_3_42/resolved/compile_context.json
- data/worlds/generated_frontier_3_42/resolved/provenance_manifest.json
- data/worlds/hero_guild_routing/resolved/assembly_report.json
- data/worlds/hero_guild_routing/resolved/compile_context.json
- data/worlds/hero_guild_routing/resolved/provenance_manifest.json
- data/worlds/highland_traverse/resolved/assembly_report.json
- data/worlds/highland_traverse/resolved/compile_context.json
- data/worlds/highland_traverse/resolved/provenance_manifest.json
- data/worlds/highland_traverse/resolved/validation_report.json
- data/worlds/lifecycle_full_coverage_world/resolved/assembly_report.json
- data/worlds/lifecycle_full_coverage_world/resolved/compile_context.json
- data/worlds/lifecycle_full_coverage_world/resolved/provenance_manifest.json
- data/worlds/resource_dense_basin/resolved/assembly_report.json
- data/worlds/resource_dense_basin/resolved/compile_context.json
- data/worlds/resource_dense_basin/resolved/provenance_manifest.json
- data/worlds/sandbox_world/resolved/assembly_report.json
- data/worlds/sandbox_world/resolved/compile_context.json
- data/worlds/sandbox_world/resolved/provenance_manifest.json
- data/worlds/sandbox_world/resolved/validation_report.json
- data/worlds/simq_routing_test/resolved/assembly_report.json
- data/worlds/simq_routing_test/resolved/compile_context.json
- data/worlds/simq_routing_test/resolved/provenance_manifest.json
- data/worlds/simq_scale_stress_seed42/resolved/assembly_report.json
- data/worlds/simq_scale_stress_seed42/resolved/compile_context.json
- data/worlds/simq_scale_stress_seed42/resolved/provenance_manifest.json
- data/worlds/swamp_border_world/resolved/assembly_report.json
- data/worlds/swamp_border_world/resolved/compile_context.json
- data/worlds/swamp_border_world/resolved/provenance_manifest.json
- data/worlds/unit_faction_tension/resolved/assembly_report.json
- data/worlds/unit_faction_tension/resolved/compile_context.json
- data/worlds/unit_faction_tension/resolved/provenance_manifest.json
- data/worlds/unit_faction_tension/resolved/validation_report.json
- data/worlds/unit_information_density/resolved/assembly_report.json
- data/worlds/unit_information_density/resolved/compile_context.json
- data/worlds/unit_information_density/resolved/provenance_manifest.json
- data/worlds/unit_information_routing_pilot/resolved/assembly_report.json
- data/worlds/unit_information_routing_pilot/resolved/compile_context.json
- data/worlds/unit_information_routing_pilot/resolved/provenance_manifest.json
- data/worlds/unit_information_source/resolved/assembly_report.json
- data/worlds/unit_information_source/resolved/compile_context.json
- data/worlds/unit_information_source/resolved/provenance_manifest.json
- data/worlds/unit_selfmodel_pilot/resolved/assembly_report.json
- data/worlds/unit_selfmodel_pilot/resolved/compile_context.json
- data/worlds/unit_selfmodel_pilot/resolved/provenance_manifest.json
- data/worlds/urban_political/resolved/assembly_report.json
- data/worlds/urban_political/resolved/compile_context.json
- data/worlds/urban_political/resolved/provenance_manifest.json
- docs/guidelines/intentional_divergences.md
- docs/mechanics/03_economic_laws.md
- docs/mechanics/04_strategic_cognition.md
- docs/mechanics/content_usage_matrix.md
- docs/simulation/town_contract.md
- docs/simulation_quality/event_type_coverage.md
- registries/mechanisms.yaml
- src/ai/goals/__init__.py
- src/ai/goals/gear_scorer.py
- src/ai/goals/live_record_route.py
- src/content/gear_settings.py
- src/content/matrix_settings.py
- src/content/repository.py
- src/content/schema.py
- src/content/settings_schema.py
- src/core/conservation.py
- src/core/equipment.py
- src/core/items.py
- src/core/strategic.py
- src/core/update_models/resources.py
- src/core/updates.py
- src/engine/building_services.py
- src/engine/domain/action_router.py
- src/engine/economy.py
- src/engine/gear_offer.py
- src/engine/gear_ways.py
- src/engine/known_places.py
- src/engine/pipeline_phases/actions.py
- src/engine/shop.py
- src/engine/shop_purchase.py
- src/engine/shop_sale.py
- src/engine/tactical_objective.py
- src/observability/extraction/economy.py
- src/observability/extraction/strategy.py
- src/observability/shapers/economy.py
- src/strategy/errand.py
- src/systems/economy_systems/market.py
- src/town/shop.py
- src/worldassembly/building_profile.py
- src/worldassembly/context.py
- src/worldassembly/models.py
- src/worldbuilding/compiler.py
- tests/integration/optimization/test_force_full_scan_dirty_set_completeness.py
- tests/mechanic_scenarios/test_a_body_buys_better_gear.py
- tests/mechanic_scenarios/test_a_full_shop_buys_nothing.py
- tests/unit/content/test_coin_settings.py
- tests/unit/content/test_gear_settings.py
- tests/unit/engine/test_gear_buy_errand.py
- tests/unit/engine/test_gear_offer.py
- tests/unit/engine/test_known_places_writer.py
- tests/unit/observability/test_gear_buy_events.py
- tests/unit/tools/test_mechanism_registry_completeness_check.py
- tests/unit/world/test_a_full_shop_buys_only_what_fits.py
- tests/unit/world/test_economy_contract.py
- tests/unit/world/test_shop_resolves_through_service_reach.py
- tests/unit/worldbuilding/test_first_coin_is_declared_content.py
- tools/rpg_measure/goal_classes.json

## Completion Summary
Shops start with gear; a body with coin above its kept-back reserve that knows a shop walks there, buys one better piece and wears it. The errand's start and end and what a buy paid are events.
