# Tests that name an item the content does not have: verdicts (read 2026-12-23, no run)

Source: unknown_item_id_scan.txt (102 rows). The scan finds the nine ids other than `gold` anywhere as a literal, and any other unknown id (and `gold`) in an ItemStack, item_id or yields_item position. It does NOT see unknown ids in equipment slots or loot tables (test_durability_repair.py has `iron_helmet`, for example): extend it before the final list.

What tells the refusals apart: the interaction path writes `rejections_delta[UNKNOWN_ITEM_REJECTION_KEY]` and a rejection event with ReasonCode.UNKNOWN_ITEM (src/engine/interaction.py), so a test can assert its absence. The transfer resolver answers INVENTORY_FULL for an unknown item too, so there only a content item proves anything.

## Fix in this PR: passes, or partly passes, only because the item is unknown
| test | id | change |
|---|---|---|
| resource/test_resource_conservation_regression.py test_corpse_conservation_full_inventory | gold_coin | content item; assert no UNKNOWN_ITEM rejection |
| core/test_interaction_recovery.py test_weight_pressure_enforcement | ore | iron_ore, limit 2.5 with two wood carried; assert no UNKNOWN_ITEM rejection |
| resource/test_equipment_chests_storage.py test_auto_equip_ranking | bread | travel_ration |
| observability/test_starvation_death_record.py, all uses | bread | travel_ration: the wolf line, "every way tried", the judged set and the two-run test compare empty sets today |
| resource/test_inventory_serialization.py and test_item_inventory_contract.py, slot parts | bread | travel_ration |
| resource/test_equipment_ranking.py test_should_replace | wooden_club | rusted_sword (attack 3 in the content) |
| combat/test_combat_matrix.py test_xp_rejected_when_inventory_full | IRON_ORE | iron_ore |
| integration/pipeline/test_transaction_completion.py test_shop_gold_not_spent_if_inventory_full | healing_potion | small_potion; assert the reason. Its shop "shop_1" may not exist: check that this is not the real refusal |
| same file, test_quest_reward_with_item_rejected_on_full_inventory | legendary_sword | iron_sword |
| kernel/test_replay_determinism.py (the INVENTORY_FULL trace) | iron | iron_ore; check that the bag really is full |
| engine/test_lodging_no_bed_and_arrival.py starving lodger | bread | travel_ration: the sleeper has nothing to eat today, so the compared decisions are poorer |

Paths are under tests/unit unless they start with integration.

## Still to check
- resource/test_conservation_rejection_paths.py carried_food_not_carried (bread): does an unknown food give the same reason? Use travel_ration.
- observability/test_run_ledger.py (bread, 4 uses): does the ledger read the item table?
- integration/pipeline/test_mutation_boundary.py: legendary_sword (is the update stripped whatever the item is?) and gold at line 184 (asserts that resource_transfers is empty, which the resolver may do for any intent).
- ai/test_food_observation.py (berries), domains/progression/test_phase6_possession_understanding_service.py (broken_mug: the item is meant to be junk; is "unknown" the point?).
- Not read yet: domains/adventure/test_phase3_route_generator.py:136 (ore), domains/faction/test_faction_decision_phase.py:207 (ORE), economy/test_economy_health_monitor.py:122 (gold_coin), world/test_risen.py:31 (potion), world/test_guild_pipeline.py:59.

## No change: the item table is not what the test is about
- Declares the item itself: test_race_conditions_v2.py, test_economy_hardening.py, test_buy_price_independent_of_host_timing.py, test_rpg_advancement.py.
- Unknown on purpose: test_interaction_unknown_item_diagnostic.py, test_resource_opportunity_provider.py, test_every_material_item_sells_as_spare.py.
- Picks the first real food from a list, now wild_berries: test_held_eat_failure_ends_task.py, test_free_meal_removed.py.
- WOOD, ORE or ore is a node kind or a resource_type, not an item: the 22 files of the scan with only such hits, and wood_log or iron as a yield nobody harvests (test_demographics.py twice, test_dirty_parity.py, test_dirty_set_integrity.py, test_force_full_scan_phase_compliance.py, test_apply_plan_parity.py, test_strategic_lifecycle_v2.py, test_scenario_staging.py, test_capability_confidence_scoring.py, test_depletion_scoring.py).
- Only fills a slot, or is stored and read back: test_resource_conservation_v2.py (WOOD), test_p1_replay_fidelity.py (junk), test_perf_metropolis.py (junk), test_authoritative_state_contract.py, test_state_presenter.py, test_item_owner_history_corpus.py, test_information_seeking.py, test_durable_records_round_trip.py, helpers aged_entity.py and presets.py, test_classes_loadouts.py, test_chest_loot_and_apply, test_nightly_batch_metrics.py.
- Refused because it is not carried: test_grouped_trial_sees_its_own_earlier_intents.py (coal).
- Expects the bread on purpose: test_first_coin_is_declared_content.py (TCK-20261223-THE-INN-STOCKS-BREAD-THAT-IS-NOT-A-CONTENT-ITEM).

## The estate rule
docs/mechanics/03_economic_laws.md:138: "an heir takes the dead entity's items and coin atomically". Code: `_estate_transfers`, src/systems/lifecycle_systems/lifecycle.py. The items an heir does not take stay on the dead entity's body (same docstring), so nothing vanishes. Cite both in the heir tests.
