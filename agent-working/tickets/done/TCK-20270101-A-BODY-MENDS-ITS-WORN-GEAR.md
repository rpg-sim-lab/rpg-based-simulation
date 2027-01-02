---
status: historical
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20270101-A-BODY-MENDS-ITS-WORN-GEAR
phase: done
date: 2027-01-01
tags: []
---

# TCK-20270101-A-BODY-MENDS-ITS-WORN-GEAR

## Title
A body mends its worn gear, and mending takes time

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
Taken out of TCK-20261229-CRAFT-AND-REPAIR-TAKE-TIME. Gear wears out in play, and nothing makes a body mend it: no goal asks for a repair. The price is wrong too: a broken rusted sword costs more to mend than a new one. Lengths are values (#1093 8171370268), a deal is settled at its end (8173992764). Design: rpg-designer, 2027-01-01, first values.

## Scope
1. Repair is a row of the action record: 40 ticks, no attribute, no stamina price, stopped by a hard hit, nothing kept. The customer stands at the smith for it; with a kit it is done anywhere no enemy in reach acts, for one kit.
2. One repair mends all worn pieces as far as the coin goes: the weapon first, then the most worn; a piece may be mended in part. Nothing payable: refused, with the reason "no coin". What is worn at the end is mended and charged.
3. A full mend costs half of the piece's base value, a part its share, at least 1 coin in all. Both numbers are content. An intended divergence.
4. Mending is a second way of the gear goal (`mend`), not a new goal: offered when a worn piece is at durability 50 or less and the body can pay to above 50 or carries a kit. Bids as for buying; the gain is the piece's worth times its missing share.

## Out of Scope
Crafting; a smith's practice; leaving a thing at the smith; what a body strikes with while its weapon is broken.

## Acceptance Criteria
- Real kernel, default flags, a guard and an adventurer with an iron sword at 30: each walks to the smith, stands for 40 ticks, the sword is at 100, and its purse has exactly 28 coins less and the smith's 28 more.
- Controls: a sword at 60 stays; no coin, it stays; a hard hit at tick 20 leaves sword and purses unchanged; a rusted sword at 0 costs 5.
- Every length, price and limit is a value; a wrong one stops the load and names the row.
- Watch: mended pieces a day, pieces at 0 in use. Wrong if: a body goes to the smith twice within a day for the same piece without having fought.

## Related Tickets
- TCK-20261229-EVERY-ACTION-TAKES-TIME-EPIC
- TCK-20261230-A-REFUSED-VISIT-ENDS-AND-THE-BODY-LOOKS-ELSEWHERE (first: same files)
- TCK-20261229-CRAFT-AND-REPAIR-TAKE-TIME

## Related Docs
- docs/mechanics/03_economic_laws.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20270101-A-BODY-MENDS-ITS-WORN-GEAR/

## Related Code Areas
the action record; repair; the gear goal

## Assumptions / Open Questions
None for the owner.

## Implementation Notes
- With main (#1557) taken in: what a mend is worth is weighed by the same rule as choosing what to wear (`wear_rule`: a weapon counts with its normal attack). The join had left the old reach number in the call; the type check found it.
Steps 1 and 2 of the plan are built; nothing changes in play.
- Step 1: `ActionRequest` (sort, target, `what`) in `body_actions.py` replaces `requested_target` and `_sort_at`; `find`, `refuse` and `plan` get the whole request. `TargetSort.SELF` added. The action record already saved `what`, so no saved field is new.
- Step 2: sort `mend` and row `repair`, the row value `not_begun`, the one-record family `mend_settings`, the item field `used_by_action` (`use_kind` says a kind of use, not an action row), the worn-piece list and the sum (`engine/mending.py`).
- `engine/mending.py` is bound to no mechanism: none holds `engine/repair.py`. The pinned count of unbound files goes from 303 to 304.
- `CatalogRepository` was at the code health class-length limit; the fingerprint is now a module-level function, same hash.

Step 3 is built: mending takes 40 ticks. Nobody asks for it yet (step 4).
- `REPAIR` only asks; `target_id` is the smith, without one it is the kit (`TargetSort.SELF`). Sort `mend` in `body_actions.py`; `engine/repair.py` and `execute_repair` are gone.
- `mending.mend_offer` is the one answer to what a body can mend now. The smith's budget is the purse less `coin_reserve()`.
- `tactical_threat.under_blows` is asked in the common `_start` for a row that names `under_blows`.
- A sort's end may return a reason, counted in `rejections_delta`: `MEND_NO_COIN`, `MEND_NOTHING_TO_MEND`.
- The resolver's kit transfer is source kind `CARRIED_KIT`.
- Blacksmiths already start with two repair kits (`blacksmith_toolkit`, used by `village_blacksmith`): nothing to change for review ruling 8.
- The unbound-file pin is 303 again.

Steps 4 and 5 are built: a body asks for the repair.
- `ErrandAct.MEND`, a second row in `gear_settings.options` and a second row in `errand_ways.WAYS` (`from_reach`, so a kit is used at once and a smith is walked to).
- `mending.lifted_pieces` (on `mend_offer`) and `mending.needs_mending` answer the offer, the errand's "something to do" and its ARRIVED. The gain is the largest worth times missing share among the lifted pieces (`EquipmentService.mend_worth`).
- The kit's errand target is `body_target(own id)`. With a kit carried only the kit's way is offered. Both engine reads reach `strategy.errand` through `ErrandWorld`.
- A partial mend that leaves a piece at the line with no coin for it ends the errand REFUSED, as the plan says; the place rests a day either way.

How a guard comes by more than the kept 20 coins (read from code, not run): it starts with exactly 20 (`guard_basic_kit`), and the paid ways in are a quest's coin reward and a shift's wage, which only the hunger goal's earn step opens, for a body the inn would not serve a meal. So a guard mends only after such income; looting and selling loot were not traced.

Step 6 is built: mending is recorded, counted and documented.
- A finished repair is one `gear_mended` event (pieces with slot, item and points; price; kit or not). It is read from a purchase note with `mended` and `with_kit`, so the tick update has no new field; shop buys skip those notes. A refused repair has no event of its own: a refused mending errand is `gear_errand_ended` with act `mend`. A refusal outside an errand is only counted in `rejections_delta`.
- `equipment_durability_changed` names `item_id` only when a filled slot reaches 0, so the pinned event corpus is not regenerated for other changes.
- `nightly_batch_mending` counts by simulated day and kind: pieces mended at a smith and with a kit, pieces at 0 in a filled slot, refused mending errands, second smith mends of a slot within a day with no attack on or by the body. The report table adds runs and days together; the days are in the cell. A piece at 0 from the start writes no event and is not counted.
- `CARRIED_KIT` is declared in the gate metrics' transfer sources (missing since step 3). The gate then reads an `O4.accepted` key for it; whether its baseline files need that row was not checked.
- Docs: ch03 (repair), ch04 (gear goal), conservation contract, known limitations, ME-S24, event ledger and coverage, three parity notes, divergence 2.368.

Older tests restated to the new price and the 40 ticks:
- `unit/resource/test_durability_repair.py` `test_repair_cost_calculation`: the ask mends nothing; the end charges half the value's share.
- `unit/resource/test_rewards_repair_and_fees.py`, three repair tests: they called `execute_repair`, which is gone; they now run the last tick of the action.
- `unit/world/test_building_services_land_with_their_action.py`: a repair lands at its action's end; coin at or under the kept-back 20 is refused and counted.
- `mechanic_scenarios/test_act_proposal_services_once_through_the_real_tick.py` `test_REPAIR_is_charged_once`: 24 coins at the last tick, not 30 in one tick.

Repairs after the two reviews (run 5):
- The length of a repair is its action row only: `Way.stay_ticks` may be a function of the body (`mending.mend_ticks`); `better_gear` in `hazard_settings.yaml` is 300 again.
- A running act is priced by what is left of it also when the goal names `building:<n>` or `body:<n>`: `core/action_record.names_target`.
- A start refused under blows is counted as `ACTION_UNDER_BLOWS`. The reach rule is `tactical_threat.strike_reach`.
- `EquipmentService.repair_equipment` is deleted (no caller). Texts corrected: content usage matrix, ME-S24 title, SUB-377, `mechanisms.yaml`.
- The gate baseline needs no row for `CARRIED_KIT` (planner).

## Test Summary
- On the finished code (before main with the stamina change): units, economy and scene tests 10,367 passed, mypy clean.
- After main was taken in: the own scenes and the slow scenes in a host kit; the PR's CI runs unit, integration, scene and architecture lanes on the final head.

## Files Changed
- config/simulation_quality/scoring_weights.yaml
- data/content/actions/action_rows.yaml
- data/content/actions/mend_settings.yaml
- data/content/strategy/gear_settings.yaml
- data/content/world/items.yaml
- docs/engine/known_limitations.md
- docs/event_ledger/entity.yaml
- docs/guidelines/intentional_divergences.md
- docs/mechanics/03_economic_laws.md
- docs/mechanics/04_strategic_cognition.md
- docs/mechanics/content_usage_matrix.md
- docs/mechanics/resource_conservation_contract.md
- docs/parity_ledger/combat_movement.yaml
- docs/parity_ledger/substrate.yaml
- docs/parity_ledger/town_resource.yaml
- docs/simulation_quality/event_type_coverage.md
- docs/world_rules/scenarios/material-economy-batch-08.md
- registries/mechanisms.yaml
- src/ai/goals/gear_scorer.py
- src/ai/goals/land_price.py
- src/ai/goals/live_record_route.py
- src/content/action_checks.py
- src/content/action_schema.py
- src/content/actions.py
- src/content/matrix_settings.py
- src/content/repository.py
- src/content/schema.py
- src/core/action_record.py
- src/core/busy.py
- src/core/conservation.py
- src/core/equipment.py
- src/core/strategic.py
- src/core/update_models/resources.py
- src/engine/danger_reports.py
- src/engine/domain/action_router.py
- src/engine/domain/core_actions.py
- src/engine/economy.py
- src/engine/errand_ways.py
- src/engine/mending.py
- src/engine/pipeline_phases/actions.py
- src/engine/pipeline_phases/body_actions.py
- src/engine/repair.py
- src/engine/tactical.py
- src/engine/tactical_threat.py
- src/observability/extraction/economy.py
- src/observability/extraction/entity.py
- src/observability/extraction/vitals.py
- src/observability/rpg_gate_metrics.py
- src/strategy/errand.py
- tests/mechanic_scenarios/test_a_body_mends_its_worn_gear.py
- tests/mechanic_scenarios/test_act_proposal_services_once_through_the_real_tick.py
- tests/unit/content/test_gear_settings.py
- tests/unit/content/test_mend_settings.py
- tests/unit/engine/test_body_actions.py
- tests/unit/engine/test_gear_mend_errand.py
- tests/unit/engine/test_mend_action.py
- tests/unit/engine/test_mending.py
- tests/unit/engine/test_true_map_place_lookups_have_an_allowlist.py
- tests/unit/observability/test_gear_mend_events.py
- tests/unit/resource/test_conservation_rejection_paths.py
- tests/unit/resource/test_durability_repair.py
- tests/unit/resource/test_resolver_every_accepted_result_balances.py
- tests/unit/resource/test_rewards_repair_and_fees.py
- tests/unit/tools/test_mechanism_registry_completeness_check.py
- tests/unit/tools/test_nightly_batch_mending.py
- tests/unit/world/test_building_services_land_with_their_action.py
- tools/test_architecture/daily_report_mending.py
- tools/test_architecture/daily_report_sections.py
- tools/test_architecture/nightly_batch_mending.py
- tools/test_architecture/nightly_batch_metrics.py

## Completion Summary
A body wants its worn gear mended: at a smith for coin or anywhere with a kit, 40 ticks, settled on the last one. One repair mends every worn piece as far as the coin goes. Mending never begins under blows, and a hard hit stops it without loss. New event `gear_mended`. Divergence 2.368. Two design checks and a fresh review; their finds are mended.
