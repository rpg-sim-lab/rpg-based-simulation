"""F1 (M1 item 4, spec items 2-6, "Own-job counts (HARD)"): decision-path place lookups that read the true map, outside world build and arrival, reach 0.
TCK-20261210-SUBJECTS-FIND-WORK-SHOPS-AND-TOWN-FROM-THEIR-KNOWN-PLACES (S2b-i).

``ALLOWLIST`` was filled from the one scan (s2b_f1_scan_v1.py, 182 keys on 771d0c525, reviewed by rpg-planner with five rows traced by caller): the six keys S2b-i removed are gone from it, so 176 remain; the test's first run with them shows 0 unlisted and 0 stale, which is the proof that the scan and this test apply the same rules.

The scan is an ``ast`` read of every ``src/**/*.py``: a CALL of a true-map helper, or a READ of ``.buildings`` / ``.resource_nodes`` / ``.corpses`` / ``.town_center`` / ``.town_tiles``. Each hit is a key ``(file, enclosing function, name)``.
The allowlist maps a key to a reason. The test fails on (1) a hit with no entry (a new true-map lookup), (2) an entry with no hit (stale), (3) a reason outside the closed set. ``S2B_II: <ticket>`` marks a site the follow-up ticket removes; the number of those is F1 and is printed;
F1 = 0 when none is left (the S2b-ii close)."""
import ast
from pathlib import Path

HELPERS = {"nearest_building", "nearest_resource_node", "get_nodes_near", "nearest_sale", "nearest_work", "nearest_inn", "nearest_serving"}
ATTRS = {"buildings", "resource_nodes", "corpses", "town_center", "town_tiles"}
REASONS = ("WORLD_BUILD", "ARRIVAL_OR_ACTION", "CHOSEN_TARGET", "WORLD_SIM", "OFFLINE_TOOL", "INFRA", "OBSERVER", "KNOWN_PLACE_MODULE", "TELLER_REGION")
S2B_II_HALLS = "S2B_II: TCK-20261226-GUILD-TARGETS-COME-FROM-KNOWN-HALLS"
S2B_II_TOWN = "S2B_II: TCK-20261226-TOWN-TARGETS-COME-FROM-KNOWN-PLACES"
S2B_II = (S2B_II_HALLS, S2B_II_TOWN)

# (file, enclosing function, name) -> reason. Every entry carries one of REASONS or one of S2B_II (the sites S2b-ii removes: F1 = their count).
ALLOWLIST = {
    ('src/ai/goals/adventure_scorer.py', 'AdventureGoalScorer._resolve_placeholder_target_pos', 'town_center'): S2B_II_TOWN,
    ('src/ai/goals/live_record_route.py', '_earn_objective', 'buildings'): 'CHOSEN_TARGET',
    ('src/ai/goals/opening_steps.py', '_forage_step', 'resource_nodes'): 'CHOSEN_TARGET',
    ('src/ai/goals/scorers.py', 'CombatRetreatScorer.score', 'town_center'): S2B_II_TOWN,
    ('src/ai/goals/scorers.py', 'GuildNeedScorer.score', 'nearest_building'): S2B_II_HALLS,
    ('src/ai/goals/scorers.py', 'HarvestScorer.score', 'resource_nodes'): 'CHOSEN_TARGET',
    ('src/ai/goals/scorers.py', 'TownScorer.score', 'town_center'): S2B_II_TOWN,
    ('src/engine/pipeline_phases/guild_join.py', 'GuildJoinPhase._hall_reached', 'buildings'): 'CHOSEN_TARGET',
    ('src/api/presenters/manifest_presenter.py', 'ManifestPresenter.present_manifest', 'buildings'): 'OBSERVER',
    ('src/api/presenters/metadata_presenter.py', 'MetadataPresenter.present_buildings', 'buildings'): 'OBSERVER',
    ('src/api/presenters/state_presenter.py', 'StatePresenter.present_full', 'corpses'): 'OBSERVER',
    ('src/api/presenters/state_presenter.py', 'StatePresenter.present_static', 'buildings'): 'OBSERVER',
    ('src/api/presenters/state_presenter.py', 'StatePresenter.present_static', 'resource_nodes'): 'OBSERVER',
    ('src/certification/scenarios.py', 'GameplayInjector.build_harvest_test', 'resource_nodes'): 'WORLD_BUILD',
    ('src/certification/scenarios.py', 'GameplayInjector.build_integrated_loop', 'resource_nodes'): 'WORLD_BUILD',
    ('src/content/reference_graph.py', 'ContentReferenceGraph.add_module_edges', 'buildings'): 'WORLD_BUILD',
    ('src/content/repository.py', 'CatalogRepository._registries_by_kind', 'buildings'): 'WORLD_BUILD',
    ('src/content/repository.py', 'CatalogRepository.get_building', 'buildings'): 'WORLD_BUILD',
    ('src/content/validator.py', 'CatalogValidator._validate_building_relations', 'buildings'): 'WORLD_BUILD',
    ('src/content/validator.py', 'CatalogValidator._validate_recipe_relations', 'buildings'): 'WORLD_BUILD',
    ('src/core/conservation.py', 'ResourceTransactionResolver.resolve', 'buildings'): 'ARRIVAL_OR_ACTION',
    ('src/core/conservation.py', 'ResourceTransactionResolver.resolve', 'resource_nodes'): 'ARRIVAL_OR_ACTION',
    ('src/core/conservation.py', '_corpse_now', 'corpses'): 'ARRIVAL_OR_ACTION',
    ('src/core/conservation.py', '_corpse_result', 'corpses'): 'ARRIVAL_OR_ACTION',
    ('src/core/conservation.py', '_service_credit', 'buildings'): 'ARRIVAL_OR_ACTION',
    ('src/core/conservation.py', '_shop_sell_result', 'buildings'): 'ARRIVAL_OR_ACTION',
    ('src/core/conservation.py', '_wage_result', 'buildings'): 'ARRIVAL_OR_ACTION',
    ('src/core/conservation.py', 'is_no_payee', 'buildings'): 'ARRIVAL_OR_ACTION',
    ('src/core/dirty.py', 'DirtySet.from_update', 'town_tiles'): 'INFRA',
    ('src/core/dirty.py', 'DirtySetBuilder.build', 'buildings'): 'INFRA',
    ('src/core/dirty.py', 'DirtySetBuilder.build', 'corpses'): 'INFRA',
    ('src/core/dirty.py', 'DirtySetBuilder.mark_from_update', 'buildings'): 'INFRA',
    ('src/core/dirty.py', 'DirtySetBuilder.mark_from_update', 'corpses'): 'INFRA',
    ('src/core/dirty.py', 'DirtySetBuilder.mark_from_update', 'town_tiles'): 'INFRA',
    ('src/core/state.py', 'AuthoritativeState.__post_init__', 'resource_nodes'): 'INFRA',
    ('src/core/state.py', 'AuthoritativeState.to_readonly', 'buildings'): 'INFRA',
    ('src/core/state.py', 'AuthoritativeState.to_readonly', 'corpses'): 'INFRA',
    ('src/core/state.py', 'AuthoritativeState.to_readonly', 'resource_nodes'): 'INFRA',
    ('src/core/state.py', 'AuthoritativeState.to_readonly', 'town_tiles'): 'INFRA',
    ('src/core/state.py', 'AuthoritativeState.validate_dirty_set', 'buildings'): 'INFRA',
    ('src/core/state.py', 'AuthoritativeState.validate_dirty_set', 'resource_nodes'): 'INFRA',
    ('src/core/treasury.py', 'total_coin', 'buildings'): 'ARRIVAL_OR_ACTION',
    ('src/domains/campaigns/orchestrator.py', 'CampaignOrchestrator._build_initial_state', 'buildings'): 'WORLD_BUILD',
    ('src/domains/demographics/cohort.py', 'compute_regional_scarcity', 'resource_nodes'): 'WORLD_SIM',
    ('src/domains/world_emergence/quest_grammar.py', 'check_resource_availability', 'resource_nodes'): 'WORLD_SIM',
    ('src/engine/apply.py', 'ApplyPath.apply_generation', 'town_center'): 'INFRA',
    ('src/engine/apply.py', 'ApplyPath.apply_generation', 'town_tiles'): 'INFRA',
    ('src/engine/apply_plan.py', 'ApplyPlanBuilder._makes_body', 'corpses'): 'INFRA',
    ('src/engine/apply_plan.py', 'ApplyPlanBuilder.build_plan', 'buildings'): 'INFRA',
    ('src/engine/apply_plan.py', 'ApplyPlanBuilder.build_plan', 'corpses'): 'INFRA',
    ('src/engine/apply_plan.py', 'ApplyPlanBuilder.build_plan', 'resource_nodes'): 'INFRA',
    ('src/engine/blacksmith.py', 'BlacksmithSystem.enforce', 'buildings'): 'ARRIVAL_OR_ACTION',
    ('src/engine/building_arrival.py', '_bed_arrival', 'buildings'): 'ARRIVAL_OR_ACTION',
    ('src/engine/building_arrival.py', '_hunger_arrival', 'buildings'): 'ARRIVAL_OR_ACTION',
    # Scans only corpses at the position of the corpse SpatialQueryService already mapped from the body's target (the loot taboo's fallback to another corpse on that tile).
    ('src/engine/carcass.py', 'lootable_corpse', 'corpses'): 'ARRIVAL_OR_ACTION',
    ('src/engine/checkpoint.py', 'CanonicalStateHasher._entity_and_world_fields', 'buildings'): 'INFRA',
    ('src/engine/checkpoint.py', 'CanonicalStateHasher._entity_and_world_fields', 'corpses'): 'INFRA',
    ('src/engine/checkpoint.py', 'CanonicalStateHasher._entity_and_world_fields', 'resource_nodes'): 'INFRA',
    ('src/engine/checkpoint.py', 'CanonicalStateHasher._entity_and_world_fields', 'town_tiles'): 'INFRA',
    ('src/engine/checkpoint.py', 'CanonicalStateHasher._scalar_fields', 'town_center'): 'INFRA',
    ('src/engine/domain/core_actions.py', 'interact_target_unavailable', 'resource_nodes'): 'ARRIVAL_OR_ACTION',
    ('src/engine/domain/core_actions.py', 'start_refusal', 'resource_nodes'): 'ARRIVAL_OR_ACTION',
    ('src/engine/domain/core_actions.py', '_thing_at', 'corpses'): 'ARRIVAL_OR_ACTION',
    ('src/engine/pipeline_phases/body_actions.py', '_target_of', 'resource_nodes'): 'ARRIVAL_OR_ACTION',
    ('src/engine/pipeline_phases/body_actions.py', '_target_of', 'corpses'): 'ARRIVAL_OR_ACTION',
    ('src/engine/pipeline_phases/body_actions.py', '_target_of', 'buildings'): 'ARRIVAL_OR_ACTION',   # the building the task names, by its number
    ('src/engine/pipeline_phases/body_actions.py', '_end_take', 'corpses'): 'ARRIVAL_OR_ACTION',   # the coin of the carcass the body is looting
    ('src/engine/pipeline_phases/body_actions.py', '_node_offer', 'resource_nodes'): 'ARRIVAL_OR_ACTION',
    ('src/engine/pipeline_phases/body_actions.py', '_corpse_offered', 'corpses'): 'ARRIVAL_OR_ACTION',
    ('src/engine/pipeline_phases/body_actions.py', '_find_work', 'buildings'): 'ARRIVAL_OR_ACTION',   # the building of the running shift, by its number
    ('src/engine/pipeline_phases/body_actions.py', '_find_mend', 'buildings'): 'ARRIVAL_OR_ACTION',   # the smith the REPAIR task names, by its number
    ('src/engine/pipeline_phases/body_actions.py', '_name_unknown', 'corpses'): 'ARRIVAL_OR_ACTION',
    ('src/engine/pipeline_phases/body_actions.py', '_plan_take', 'resource_nodes'): 'ARRIVAL_OR_ACTION',
    ('src/engine/pipeline_phases/body_actions.py', '_refuse_take', 'resource_nodes'): 'ARRIVAL_OR_ACTION',
    ('src/engine/economy.py', 'ResourceTransactionSystem._note_depletion', 'resource_nodes'): 'ARRIVAL_OR_ACTION',
    ('src/engine/economy.py', 'ResourceTransactionSystem._trial_group', 'buildings'): 'ARRIVAL_OR_ACTION',
    ('src/engine/executor.py', 'ConcurrentExecutionAdapter._batch_views', 'buildings'): 'INFRA',
    ('src/engine/corpse_goods.py', 'decay_triggers_phase', 'corpses'): 'WORLD_SIM',
    ('src/engine/corpse_goods.py', 'leave_decayed_goods', 'corpses'): 'WORLD_SIM',
    ('src/engine/executor.py', 'ConcurrentExecutionAdapter._batch_views', 'corpses'): 'INFRA',
    ('src/engine/executor.py', 'ConcurrentExecutionAdapter._batch_views', 'resource_nodes'): 'INFRA',
    ('src/engine/executor.py', '_carried_as_they_are', 'town_center'): 'INFRA',
    ('src/engine/executor.py', '_readonly_state_view', 'buildings'): 'INFRA',
    ('src/engine/executor.py', '_readonly_state_view', 'resource_nodes'): 'INFRA',
    ('src/engine/executor.py', '_readonly_state_view', 'town_tiles'): 'INFRA',
    ('src/engine/interaction.py', 'can_take', 'corpses'): 'ARRIVAL_OR_ACTION',
    ('src/engine/interaction.py', 'can_take', 'resource_nodes'): 'ARRIVAL_OR_ACTION',
    ('src/engine/known_places.py', '_errand_building', 'buildings'): 'ARRIVAL_OR_ACTION',   # the door verdict: the errand's building read on arrival (S2b-i review fix 2)
    ('src/engine/known_places.py', '_errand_building', 'resource_nodes'): 'ARRIVAL_OR_ACTION',   # a node id wins over a building id, as the resolver reads the objective's target
    ('src/engine/known_places.py', '_candidates', 'buildings'): 'KNOWN_PLACE_MODULE',
    ('src/engine/known_places.py', '_candidates', 'corpses'): 'KNOWN_PLACE_MODULE',
    ('src/engine/known_places.py', '_candidates', 'get_nodes_near'): 'KNOWN_PLACE_MODULE',
    ('src/engine/known_places.py', '_candidates', 'resource_nodes'): 'KNOWN_PLACE_MODULE',
    ('src/engine/known_places.py', '_gives_food_scent', 'resource_nodes'): 'KNOWN_PLACE_MODULE',
    ('src/engine/known_places.py', '_homed_places', 'buildings'): 'KNOWN_PLACE_MODULE',
    ('src/engine/known_places.py', '_homed_places', 'get_nodes_near'): 'KNOWN_PLACE_MODULE',
    ('src/engine/known_places.py', '_homed_places', 'resource_nodes'): 'KNOWN_PLACE_MODULE',
    ('src/engine/known_places.py', '_own_peoples_places', 'buildings'): 'KNOWN_PLACE_MODULE',
    ('src/engine/known_places.py', '_own_peoples_places', 'resource_nodes'): 'KNOWN_PLACE_MODULE',
    ('src/engine/known_places.py', '_still_there', 'buildings'): 'KNOWN_PLACE_MODULE',
    ('src/engine/known_places.py', '_still_there', 'corpses'): 'KNOWN_PLACE_MODULE',
    ('src/engine/known_places.py', '_still_there', 'resource_nodes'): 'KNOWN_PLACE_MODULE',
    ('src/engine/known_places.py', '_usable_node', 'resource_nodes'): 'KNOWN_PLACE_MODULE',
    ('src/engine/known_places.py', 'known_nodes_view', 'resource_nodes'): 'KNOWN_PLACE_MODULE',
    ('src/engine/known_places.py', 'late_cover_in_area', 'resource_nodes'): 'KNOWN_PLACE_MODULE',
    ('src/engine/known_places.py', 'missed_in_swept_cell', 'resource_nodes'): 'KNOWN_PLACE_MODULE',
    ('src/engine/known_places.py', 'uncovered_food_in_area', 'resource_nodes'): 'KNOWN_PLACE_MODULE',
    ('src/engine/lodging.py', '_is_leaving', 'buildings'): 'ARRIVAL_OR_ACTION',
    ('src/engine/lodging.py', '_leaving_rest_projects', 'buildings'): 'ARRIVAL_OR_ACTION',
    ('src/engine/lodging.py', '_settle_building', 'buildings'): 'ARRIVAL_OR_ACTION',
    ('src/engine/meals.py', '_corpse_offer', 'corpses'): 'ARRIVAL_OR_ACTION',   # the carcass the meal names
    ('src/engine/meals.py', '_inn_offer', 'buildings'): 'ARRIVAL_OR_ACTION',   # the inn the meal names
    ('src/engine/meals.py', 'corpse_beside', 'corpses'): 'CHOSEN_TARGET',
    ('src/engine/need_paths.py', '_nearest_inn_distance', 'buildings'): 'OFFLINE_TOOL',
    ('src/engine/need_paths.py', 'need_path_report', 'buildings'): 'OFFLINE_TOOL',
    ('src/engine/need_paths.py', 'need_path_report', 'resource_nodes'): 'OFFLINE_TOOL',
    ('src/engine/pipeline_phases/guild_visit.py', 'GuildVisitPhase.resolve', 'buildings'): 'ARRIVAL_OR_ACTION',
    ('src/engine/pipeline_phases/lead_contradiction.py', '_is_lead_contradicted', 'resource_nodes'): 'WORLD_SIM',
    ('src/engine/place_tax.py', 'reward_payer', 'buildings'): 'ARRIVAL_OR_ACTION',
    ('src/engine/rise_trigger.py', 'rise_triggers_phase', 'corpses'): 'WORLD_SIM',
    ('src/engine/risen.py', 'RisenService.process_rises', 'corpses'): 'WORLD_SIM',
    ('src/engine/scheduler.py', 'DeterministicScheduler.select_work', 'town_center'): 'WORLD_SIM',
    ('src/engine/search_cells.py', '_arrival_marks', 'town_center'): 'ARRIVAL_OR_ACTION',
    ('src/engine/shop.py', 'ShopSystem.enforce', 'buildings'): 'ARRIVAL_OR_ACTION',
    ('src/engine/spatial_query.py', 'SpatialQueryService._get_building_map', 'buildings'): 'INFRA',
    ('src/engine/spatial_query.py', 'SpatialQueryService._get_building_region_map', 'buildings'): 'INFRA',
    ('src/engine/spatial_query.py', 'SpatialQueryService._get_corpse_map', 'corpses'): 'INFRA',
    ('src/engine/spatial_query.py', 'SpatialQueryService._get_node_map', 'resource_nodes'): 'INFRA',
    ('src/engine/spatial_query.py', 'SpatialQueryService.get_nodes_near', 'resource_nodes'): 'INFRA',
    ('src/engine/spatial_query.py', 'SpatialQueryService.nearest_building', 'buildings'): 'INFRA',
    ('src/engine/spatial_query.py', 'SpatialQueryService.nearest_resource_node', 'resource_nodes'): 'INFRA',
    ('src/engine/tactical.py', 'TacticalDecisionSystem._resolve_target_position', 'buildings'): 'CHOSEN_TARGET',
    ('src/engine/tactical.py', 'TacticalDecisionSystem._resolve_target_position', 'resource_nodes'): 'CHOSEN_TARGET',
    ('src/engine/tactical_avoid.py', 'eat_at_hunger_corpse', 'corpses'): 'CHOSEN_TARGET',
    ('src/engine/tactical_objective.py', '_fatigue_arrival_waits', 'buildings'): 'CHOSEN_TARGET',
    ('src/engine/tactical_objective.py', '_place_is_gone', 'corpses'): 'ARRIVAL_OR_ACTION',   # read on arrival only: a standing carcass is not a gone place
    ('src/engine/tactical_rest.py', '_fatigue_target', 'buildings'): 'CHOSEN_TARGET',
    ('src/engine/town_resolution.py', 'TownResolutionSystem.resolve', 'town_tiles'): 'WORLD_SIM',
    ('src/engine/town_upkeep.py', 'TownUpkeepSystem.resolve', 'buildings'): 'WORLD_SIM',
    ('src/engine/town_upkeep.py', 'TownUpkeepSystem.resolve', 'town_tiles'): 'WORLD_SIM',
    ('src/engine/work_shift.py', 'inn_in_reach', 'nearest_inn'): 'KNOWN_PLACE_MODULE',
    ('src/engine/work_shift.py', 'meal_position_after', 'nearest_inn'): 'KNOWN_PLACE_MODULE',
    ('src/engine/work_shift.py', 'nearest_inn', 'buildings'): 'KNOWN_PLACE_MODULE',
    ('src/engine/world_dynamics.py', 'WorldDynamicsSystem._decay_corpses', 'corpses'): 'WORLD_SIM',
    ('src/engine/world_dynamics.py', '_meat_decayed_events', 'corpses'): 'WORLD_SIM',
    ('src/engine/world_dynamics.py', '_node_cooldown_updates', 'resource_nodes'): 'WORLD_SIM',
    ('src/engine/world_index.py', 'WorldIndexService._build_building_index', 'buildings'): 'INFRA',
    ('src/engine/world_index.py', 'WorldIndexService._build_corpse_index', 'corpses'): 'INFRA',
    ('src/engine/world_index.py', 'WorldIndexService._build_resource_index', 'resource_nodes'): 'INFRA',
    ('src/observability/extraction/resources.py', 'resource_node_events', 'resource_nodes'): 'OBSERVER',
    ('src/observability/hard_law_monitor.py', 'HardLawMonitor.check_initial_placement', 'buildings'): 'OBSERVER',
    ('src/observability/hard_law_monitor.py', 'HardLawMonitor.check_initial_placement', 'resource_nodes'): 'OBSERVER',
    ('src/observability/hard_law_monitor.py', '_lodger_violations', 'buildings'): 'OBSERVER',
    ('src/observability/rpg_gate_metrics.py', '_final_meat', 'corpses'): 'OBSERVER',
    # the run review record's static world rows: observer output; no decision reads it
    ('src/observability/review_record_rows.py', 'static_world', 'buildings'): 'OBSERVER',
    ('src/observability/review_record_rows.py', 'static_world', 'resource_nodes'): 'OBSERVER',
    ('src/observability/run_ledger.py', 'RunLedger._count_meat', 'corpses'): 'OBSERVER',
    ('src/observability/extraction/strategy.py', '_visited_building', 'buildings'): 'OBSERVER',  # the event visit_ended_unserved names the building; no subject reads it
    ('src/observability/extraction/strategy.py', '_visited_building', 'resource_nodes'): 'OBSERVER',
    ('src/observability/tick_facts.py', 'items_that_left', 'corpses'): 'OBSERVER',
    ('src/ai/goals/food_observation.py', '_objective_corpse', 'corpses'): 'OBSERVER',
    ('src/ai/goals/food_observation.py', 'hunger_corpse_target', 'corpses'): 'OBSERVER',
    ('src/ai/goals/food_observation.py', 'loot_refusal', 'corpses'): 'OBSERVER',
    ('src/observability/cause_record.py', 'CauseRecord._ate_by', 'buildings'): 'OBSERVER',
    ('src/observability/cause_record.py', 'CauseRecord._ate_by', 'resource_nodes'): 'OBSERVER',
    ('src/observability/cause_record.py', 'CauseRecord._corpse_source', 'corpses'): 'OBSERVER',
    ('src/observability/cause_record.py', 'CauseRecord._loot_food', 'corpses'): 'OBSERVER',
    ('src/observability/cause_record.py', 'CauseRecord._loot_refusals', 'corpses'): 'OBSERVER',
    ('src/observability/sleep_ledger.py', 'SleepLedger._lodging', 'buildings'): 'OBSERVER',
    ('src/observability/starvation_record.py', '_attempted_way', 'resource_nodes'): 'OBSERVER',
    ('src/observability/warehouse/provenance_lookup.py', 'ProvenanceLookupService._resolve_id_key', 'buildings'): 'OBSERVER',
    ('src/observability/warehouse/provenance_lookup.py', 'ProvenanceLookupService.get_building_origin', 'buildings'): 'OBSERVER',
    ('src/perf/scenarios.py', 'build_metropolis_state', 'resource_nodes'): 'WORLD_BUILD',
    ('src/perf/scenarios.py', 'build_mixed_state', 'resource_nodes'): 'WORLD_BUILD',
    ('src/replay/fingerprint.py', 'StateFingerprinter.get_fingerprint', 'resource_nodes'): 'INFRA',
    ('src/systems/strategic_systems/intelligence.py', 'StrategicIntelligenceSystem._evaluate_strategic_intent', 'buildings'): 'CHOSEN_TARGET',
    ('src/systems/world_systems/navigation.py', 'FlowFieldService.get_flow_direction', 'town_center'): 'CHOSEN_TARGET',
    ('src/systems/world_systems/navigation.py', 'NavigationSystem.get_next_step', 'town_center'): 'CHOSEN_TARGET',
    ('src/town/guild.py', '_vein_region_leads', 'resource_nodes'): 'TELLER_REGION',   # S3: every vein, to name its region only (stopgap, #1093 7791882043); no coordinate enters a lead
    ('src/engine/known_places.py', 'every_standing_place', 'buildings'): 'OBSERVER',   # S3: the starvation record's true column
    ('src/engine/known_places.py', 'every_standing_place', 'resource_nodes'): 'OBSERVER',
    ('src/engine/known_places.py', 'every_standing_place', 'corpses'): 'OBSERVER',
    ('src/engine/lead_search.py', 'known_node_of.yields_it', 'resource_nodes'): 'KNOWN_PLACE_MODULE',   # a known node's static item, by id
    ('src/town/home_storage.py', 'HomeStorageService.transfer_from_home', 'town_center'): 'ARRIVAL_OR_ACTION',
    ('src/town/home_storage.py', 'HomeStorageService.transfer_to_home', 'town_center'): 'ARRIVAL_OR_ACTION',
    ('src/town/shop.py', 'ShopService.buy_item', 'buildings'): 'ARRIVAL_OR_ACTION',
    ('src/town/shop.py', 'ShopService.sell_item', 'buildings'): 'ARRIVAL_OR_ACTION',
    ('src/town/town_navigation.py', 'TownNavigation.get_nearest_service', 'buildings'): 'ARRIVAL_OR_ACTION',
    ('src/town/town_navigation.py', 'TownNavigation.is_in_town', 'town_center'): 'ARRIVAL_OR_ACTION',
    ('src/world/ecology.py', 'ResourceEcologyService.process_ecology', 'resource_nodes'): 'WORLD_SIM',
    ('src/worldassembly/context.py', 'CompileContext.register_building', 'buildings'): 'WORLD_BUILD',
    ('src/worldassembly/context.py', 'CompileContext.to_dict', 'buildings'): 'WORLD_BUILD',
    ('src/worldassembly/resolver.py', 'WorldAssemblyResolver.resolve_module_contribution', 'buildings'): 'WORLD_BUILD',
    ('src/worldbuilding/camp_food.py', '_food_in_range', 'resource_nodes'): 'WORLD_BUILD',
    ('src/worldbuilding/cli.py', 'handle_inspect', 'buildings'): 'WORLD_BUILD',
    ('src/worldbuilding/compiler.py', 'WorldCompiler.compile', 'buildings'): 'WORLD_BUILD',
    ('src/worldbuilding/compiler.py', '_assert_region_references_resolve', 'buildings'): 'WORLD_BUILD',
    ('src/worldbuilding/compiler.py', '_building_till', 'buildings'): 'WORLD_BUILD',
    ('src/worldbuilding/schema.py', 'WorldSpec.validate_unique_identifiers', 'buildings'): 'WORLD_BUILD',
    ('src/worldbuilding/validator.py', 'BudgetGuardrailRule.validate', 'buildings'): 'WORLD_BUILD',
    ('src/worldbuilding/validator.py', 'BuildingRegionExistenceRule.validate', 'buildings'): 'WORLD_BUILD',
    ('src/worldgeneration/generator.py', 'WorldProceduralGenerator.generate', 'buildings'): 'WORLD_BUILD',
    ('src/worldmodules/normalizer.py', 'WorldModuleAuthoringNormalizer.normalize', 'buildings'): 'WORLD_BUILD',
}


class _Scan(ast.NodeVisitor):
    def __init__(self, rel):
        self.rel, self.stack, self.keys = rel, [], set()

    def _enter(self, node):
        self.stack.append(node.name)
        self.generic_visit(node)
        self.stack.pop()

    visit_FunctionDef = visit_AsyncFunctionDef = visit_ClassDef = _enter

    def _hit(self, name):
        self.keys.add((self.rel, ".".join(self.stack) or "<module>", name))

    def visit_Call(self, node):
        f = node.func
        name = f.id if isinstance(f, ast.Name) else (f.attr if isinstance(f, ast.Attribute) else None)
        if name in HELPERS:
            self._hit(name)
        self.generic_visit(node)

    def visit_Attribute(self, node):
        if node.attr in ATTRS and isinstance(node.ctx, ast.Load):
            self._hit(node.attr)
        self.generic_visit(node)


def _found():
    keys = set()
    for path in sorted(Path("src").rglob("*.py")):
        scan = _Scan(path.as_posix())
        scan.visit(ast.parse(path.read_text(encoding="utf-8"), filename=str(path)))
        keys |= scan.keys
    return keys


def test_every_true_map_place_lookup_is_on_the_allowlist_with_a_reason():
    unlisted = sorted(_found() - set(ALLOWLIST))
    assert not unlisted, (
        f"true-map place lookups with no allowlist entry (a subject finds places through its known places: known_place / known_places_of / known_place_of): {unlisted}"
    )


def test_no_allowlist_entry_is_stale():
    stale = sorted(set(ALLOWLIST) - _found())
    assert not stale, f"allowlist entries with no hit in src (remove them): {stale}"


def test_every_reason_is_in_the_closed_set_and_the_follow_up_count_is_printed(capsys):
    bad = {k: r for k, r in ALLOWLIST.items() if r not in REASONS and r not in S2B_II}
    assert not bad, f"reasons outside the closed set: {bad}"
    remaining = sorted(k for k, r in ALLOWLIST.items() if r in S2B_II)
    print(f"F1 = {len(remaining)} (sites S2b-ii removes)")
    assert all(isinstance(k, tuple) and len(k) == 3 for k in ALLOWLIST)
    assert len(remaining) == 4, "F1 must equal the number of sites the S2b-ii tickets remove (15 at S2b-i's close, 14 since recover stopped reading the town centre, 15 again since GuildJoinScorer reads the nearest hall of its guild like GuildNeedScorer, item 8 JOIN, 9 since the walk of a goal-less carrier to the nearest town tile was removed with its six lookups, 6 since sleep and recovery choose a bed from known places, 5 since the blocker goal stopped falling back to the town centre, 4 since the guild join reads known halls); the guild visit ticket takes it to 3 and the town ticket to 0"
