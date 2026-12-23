# Tests that name an item the content does not have: verdicts (read 2026-12-23, no run)

Source: unknown_item_id_scan.txt (102 rows). The scan finds the nine ids other than `gold` anywhere as a literal, and any other unknown id (and `gold`) in an ItemStack, item_id or yields_item position. It does NOT see unknown ids in equipment slots or loot tables (test_durability_repair.py has `iron_helmet`, for example): the scan was extended for them on 2026-12-23, see below.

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

All rows above are done (2026-12-23). Findings while doing them:
- shop_1: the resolver checks the bag before the building, so the refusal is the full bag; the test now asserts INVENTORY_FULL.
- INVENTORY_FULL trace: 16 stacks in the 16 default slots, so the bag is full for a known item.

## Checked after the first list, 2026-12-23
| test | verdict |
|---|---|
| resource/test_durability_repair.py test_broken_weapon_reverts_range | FIXED: `desert_bow` is an item in neither table, so its `if bow` skipped every assertion, on main too. Now basic_bow (range 3), no `if` |
| integration/pipeline/test_mutation_boundary.py test_mutation_boundary_strips_unauthorized_intents | FIXED: a resolved intent also leaves resource_transfers empty, so the test could not see a missing strip. Now a content item, and intent_results must be empty |
| same file, legendary_sword | iron_sword: the update is stripped whatever the item is; changed so that the item cannot be the reason |
| resource/test_conservation_rejection_paths.py carried_food_not_carried | travel_ration; same reason |
| observability/test_run_ledger.py (4 uses) | travel_ration: the ledger's diet check reads the food class of what was eaten |
| ai/test_food_observation.py (berries) | no change: node and ground item win before any item is read |
| domains/progression/test_phase6_possession_understanding_service.py (broken_mug) | no change: the table gives only the estimated value, which is not asserted |
| domains/adventure/test_phase3_route_generator.py (ore), domains/faction/test_faction_decision_phase.py (ORE), world/test_guild_pipeline.py | no change: a subject, a node kind, a yield nobody harvests |
| economy/test_economy_health_monitor.py (gold_coin) | no change: shows that carried stacks are not counted as wealth |
| world/test_risen.py (potion) | no change: corpse_remains tests only for raw meat |

### Equipment slots and loot lists (scan extended; unknown_item_id_scan_after_fix.txt)
No change, the item table is not read or the id is never applied: test_campaign_orchestrator.py (sword, sword_iron: keys and round trip), test_campaign_state.py, test_plan_revision.py (wooden_stick is "not the iron sword"), test_event_extractor_equipment_multislot.py, test_event_extractor_progression.py, test_classes_loadouts.py, test_lifecycle.py (Excalibur: the intent is read, not applied), test_durability_repair.py armour decay (iron_plate, iron_helmet: decay counts slots). Declares it itself: test_rpg_math.py heavy_anvil, test_rpg_advancement.py iron_plate.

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
