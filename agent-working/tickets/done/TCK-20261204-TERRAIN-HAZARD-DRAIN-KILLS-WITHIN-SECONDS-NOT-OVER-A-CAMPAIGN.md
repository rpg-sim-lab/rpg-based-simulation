---
status: historical
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261204-TERRAIN-HAZARD-DRAIN-KILLS-WITHIN-SECONDS-NOT-OVER-A-CAMPAIGN
phase: done
date: 2026-12-04
tags: []
---

# TCK-20261204-TERRAIN-HAZARD-DRAIN-KILLS-WITHIN-SECONDS-NOT-OVER-A-CAMPAIGN

## Title
Terrain hazard drain kills a non-immune body within seconds, not over a campaign: set its scale and cadence against HP

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Request Summary
Filed by rpg-planner per the owner's caravan-guard answer (#1045 7410095274, option (a), item 4).

`EnvironmentService.calculate_hazard_drain` is int(hazard_level × (1 + calamity) × 10), applied every tick by world_dynamics (must_run_every_tick). A hazard_level 2.0 region drains 20 HP per tick and kills a 120-HP body in 6 ticks; a 3.0 region kills it in 4 (lane B's caravan traces, executed: logs 198739c7 and 7dc98309, 30 of 30 escorts). Divergence 2.30 and docs/mechanics/05_world_evolution.md §3 describe non-native exposure as attrition over a long campaign, but no per-tick number was ever set against HP. rpg-designer's read (drafts e6470b39) calls it lethal within seconds.

## Scope
- (Done 2026-12-24, see the design ruling below.) A design read (rpg-designer) on the intended drain scale and cadence against body HP, e.g. per day or per N ticks, or a smaller per-tick scale, with every value in data/.
- Then a plan, a corpus-wide measurement, the Bible ch05 law text, the WORLD-029/WORLD-060 parity entries, and a divergence entry.

## Out of Scope
The bandit_road hazard and the escort spawn fix (TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION). Hazard immunities per faction.

## Acceptance Criteria
1. A design read sets the intended time-to-death for a non-immune body in each hazard level.
2. The drain's scale and cadence are data values with load-time validation, and the measured time-to-death matches the design within a stated tolerance.
3. Bible ch05, WORLD-029/060 and a divergence entry are updated.
4. Any gate baseline that moves is its own owner ask with measured numbers.

## Related Tickets
TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION; TCK-20260710-TOWN-COUNCIL-HAZARD-DA (2.30).

## Related Docs
docs/mechanics/05_world_evolution.md §3; docs/guidelines/intentional_divergences.md 2.30; docs/parity_ledger/world_dynamics.yaml WORLD-029, WORLD-060.

## Related Stored Artifacts
The caravan-guard investigation (rpg-caravan-guard-losses 6a34a762).

## Related Code Areas
src/world/environment.py (EnvironmentService.calculate_hazard_drain); src/world/world_dynamics.py; data/worlds/*

## Assumptions / Open Questions
Which bodies are meant to cross hazard regions, and how long they should last, is the design question.

## Durable state, lifecycle and clocks
No new state. The drain is a function of the world tick and the entity id; the loss is applied on every tick by world dynamics.

## Problem
Hazardous land took a fixed 10 HP per level on every tick, whatever the body's size: a level 2.0 region killed a 120-HP body in 6 ticks, where the docs describe slow attrition.

## Approach
The loss is a share of `max_hp`: a level 1.0 region takes the whole of it in 1200 ticks (one value in `data/content/world/hazard_settings.yaml`), paid in whole points with no new state. Authored levels, endurance and healing are unchanged.
Losses that share a tick: hunger that takes the last point left by a hit or the land ends the body on that tick and records STARVATION.

## Revert Path
Revert the PR; no stored state changes shape.

## Implementation Notes
- The design ruling below was built as written. The zero-HP fix is the one addition (yes from rpg-planner-ubuntu and rpg-planner, 2026-12-24).
- Why the addition: the independent review found that a starving body at 2 HP losing 1 HP to the land and 1 to hunger on one tick stood at 0 HP, alive, with no cause. Staged check over 360 starving bodies (levels 1 to 3, max_hp 60 to 120): 38 before the fix, longest 12 ticks; 0 after it; 0 on main, where the old drain ended the body on the next tick.
- Covered: hunger taking the last point after a surviving hit, after the land, or after both. Hunger is the only loss applied at that step: sleep debt costs no health (decision 41), and there is no thirst. Hits and the land are both judged earlier, in the refinement phases.
- The fix is in `apply.py` only. A general rule in `patches.py` (no body alive at 0 HP) was tried and dropped: it would have hidden a combat writer that wrongly says alive at 0 HP from LAW-ZERO-HP-NOT-ALIVE, and two movement tests pin that contract.
- Limit, ruled a stated limit by rpg-planner: the total is exact while the hazard level is constant. While it changes (trauma above 50) the time to die can be off by about a third at 60 max health and about 13% at 120. No tick takes more than the rate rounded up (tested).
- `wolf_den_near_forest.yaml` and `environment.md` (ENV-08): a comment and a paragraph that gave the old drain as a reason in the present tense. No authored value changed.
- Tests outside the ruling's list pinned the old numbers and were restated: weather, regional consequences, passive consequences, recovery gaps, the two death-attribution files.

## Test Summary
- Red first: the shared-tick test fails 4 of 8 on the old code with `(0 HP, alive)`, and passes 8 of 8 with the fix.
- Time to death within 5% of the design at levels 1.0 to 4.0, max_hp 60 and 900, awake and resting. Below about 40 HP rounding alone can move it by about 5%.
- Domains around the change on the merged code (engine, observability, movement, scenarios, integration world/pipeline/kernel/content, systems, world, content, architecture), not slow: 6,483 passed, 2 failed. The 2 are the simulation-mining tests, out of memory on this host while the group ran; alone they pass (12 of 12).
- Two real-kernel scenarios with a control on main 0818fa933 (seed 42, 2400 ticks, default flags, pinned governor), on the merged code. One seed each, not claimed as typical. Bodies at 0 HP alive on any tick: 0 in all four runs.

| main -> branch | frontier_living_world | highland_traverse |
|---|---|---|
| alive at the end | 25 -> 35 of 55 | 4 -> 12 of 18 |
| town_council alive | 0 -> 9 of 14 | 0 -> 7 of 12 |
| HAZARD deaths | 7 -> 0 | 14 -> 6 |
| COMBAT / DEFEAT deaths | 28 / 4 -> 26 / 2 | 0 -> 0 |

- highland_traverse: every HAZARD death, in both arms, is in mountain_pass_zone (level 2.5). With the new drain 5 townspeople and 1 merchant still die there (ticks 557 to 2,128). Nothing was tuned.
- HAZARD deaths whose last task was REST or SLEEP: 1 of 21 on main (a REST), 0 of 6 on the branch. The probe names most of the others only as an entity action, so this may undercount; the sample is small.
- Independent review, two passes; the second read the final `apply.py`. The formula matches the ruling, and no probed combination of losses and heals ends at 0 HP alive (18 cases of the same grid did with main's apply step). Its other findings are handled above or stated in the Limits of 2.291.

Two kinds, real kernel with control (`run_with_control`, owner rule #1093 8030177117): a human (100 max health) and a wolf (45), each alone in level 4.0 land, die of it after 308 and 304 ticks (computed 310) with cause HAZARD; on the same land at level 0 both end at full health. `tests/mechanic_scenarios/test_deep_land_kills_two_kinds_in_the_same_time.py`.

## Files Changed

- data/content/world/hazard_settings.yaml
- data/content/world_modules/wolf_den_near_forest.yaml
- docs/agent-monitoring/README.md
- docs/agent-monitoring/schema.md
- docs/architecture/rollout_flag_decisions_m1.md
- docs/cognition/capability_and_knowledge_contract.md
- docs/cognition/need_interpretation_contract.md
- docs/cognition/self_model_contract.md
- docs/content/pipeline_contract.md
- docs/core/items_and_inventory.md
- docs/core/update_intents.md
- docs/engine/contracts/api_protocol_contract.md
- docs/engine/contracts/frontend.md
- docs/engine/contracts/replay_contract.md
- docs/engine/contracts/tactical_contract.md
- docs/engine/deterministic_execution.md
- docs/engine/kernel.md
- docs/guidelines/intentional_divergences.md
- docs/guides/agent_session_reset_boundaries.md
- docs/guides/observability.md
- docs/guides/ticket_reporting.md
- docs/mechanics/01_entity_anatomy.md
- docs/mechanics/02_combat_laws.md
- docs/mechanics/04_strategic_cognition.md
- docs/mechanics/05_world_evolution.md
- docs/mechanics/attribute_progression_contract.md
- docs/mechanics/content_usage_matrix.md
- docs/mechanics/damage_formula_contract.md
- docs/observability/cause_record.md
- docs/observability/read_model_service_contract.md
- docs/parity_ledger/combat_movement.yaml
- docs/parity_ledger/infrastructure.yaml
- docs/parity_ledger/progression.yaml
- docs/parity_ledger/strategic_cognition.yaml
- docs/parity_ledger/substrate.yaml
- docs/parity_ledger/world_dynamics.yaml
- docs/performance/gate_conformance.yaml
- docs/performance/hash_callsite_inventory.json
- docs/performance/hash_callsite_inventory.md
- docs/performance/performance_clause_inventory.md
- docs/plans/agent_infrastructure/ai_first_hardening_epics/guardrail_enforcement_epic.md
- docs/plans/architecture/conformance_suite_design.md
- docs/plans/codebase_health/handoffs/handoff_to_testing.md
- docs/plans/codebase_health/python_code_craft_m5_structure_ticket_brief.md
- docs/plans/codebase_health/python_code_craft_roadmap.md
- docs/plans/deferred_tuning_decisions_register.md
- docs/plans/design_enhancement/performance_optimization/system_design_terms_and_concepts.md
- docs/plans/systemic_world/roadmap.md
- docs/plans/test_architecture/reference/rpg_gate_baseline_format.md
- docs/plans/test_architecture/standard_behaviour_kit.md
- docs/simulation/domains/commitment_contract.md
- docs/simulation/domains/emotion_contract.md
- docs/simulation/domains/perception_contract.md
- docs/simulation/social_systems_contract.md
- docs/simulation_quality/quality_scoring_contract.md
- docs/testing/nightly_batch_runbook.md
- docs/testing/observability_coverage.md
- docs/testing/requirement_traceability.md
- docs/world/opportunity_providers_contract.md
- docs/world_rules/capability-progression/conflict-combat.md
- docs/world_rules/knowledge-agency/agency-decision.md
- docs/world_rules/life-body/survival-needs.md
- docs/world_rules/scenarios/space-environment-batch-04.md
- docs/world_rules/space-environment/environment.md
- src/api/engine_manager.py
- src/api/presenters/state_presenter.py
- src/api/read_model_cache.py
- src/api/ws/stream.py
- src/content/matrix.py
- src/content/repository.py
- src/content/schema.py
- src/content/warmup.py
- src/core/items.py
- src/core/registries.py
- src/core/strategic.py
- src/core/updates.py
- src/engine/apply.py
- src/engine/behavior_consumers.py
- src/engine/combat.py
- src/engine/combat_rewards.py
- src/engine/kernel.py
- src/engine/lodging.py
- src/engine/replay_sink.py
- src/engine/tactical_objective.py
- src/engine/tactical_rest.py
- src/engine/world_dynamics.py
- src/observability/event_shapers.py
- src/observability/tick_facts.py
- src/systems/strategic_systems/intelligence.py
- src/world/environment.py
- tests/api/test_inert_route_gating.py
- tests/api/test_phase27_behavior_query_api.py
- tests/architecture/faction_verdict_sites.yaml
- tests/architecture/name_switch_allowlist.yaml
- tests/architecture/test_legacy_enum_usage_boundaries.py
- tests/architecture/test_phase18_cognition_migration_linter.py
- tests/architecture/test_phase19_hot_path_safety_contract.py
- tests/architecture/test_phase19_observability_boundaries.py
- tests/architecture/test_phase19_off_mode_imports_none_of_the_four.py
- tests/certification/test_phase10_enhanced_determinism_parity.py
- tests/certification/test_phase28_behavior_observability_rollout_gate.py
- tests/conftest.py
- tests/integration/campaigns/test_phase9_campaign_runner.py
- tests/integration/campaigns/test_phase9_life_arc_campaigns.py
- tests/integration/combat/test_relation_combat_integration.py
- tests/integration/content/test_kernel_with_a_refused_catalog.py
- tests/integration/domains/combat_engagement/test_phase4_combat_engagement_phase.py
- tests/integration/domains/cooperation/test_phase7_cooperation_phase.py
- tests/integration/domains/progression/test_phase6_progression_conversion_phase.py
- tests/integration/domains/world_emergence/test_phase8_world_emergence_phase.py
- tests/integration/kernel/test_phase10_replay.py
- tests/integration/observability/test_gate_validity_checks_fire_through_the_real_kernel.py
- tests/integration/observability/test_phase20_phase_timing_integration.py
- tests/integration/observability/test_phase21_non_blocking_event_emission.py
- tests/integration/observability/test_phase21_worker_failure_isolation.py
- tests/integration/observability/test_phase22_behavior_worker_from_jsonl.py
- tests/integration/observability/test_phase22_behavior_worker_from_stream.py
- tests/integration/observability/test_phase23_behavior_timeline_episode_artifacts.py
- tests/integration/observability/test_phase24_behavior_metric_artifacts.py
- tests/integration/observability/test_phase25_postrun_behavior_analysis.py
- tests/integration/observability/test_phase26_behavior_scorecard_artifacts.py
- tests/integration/observability/test_phase27_behavior_dataset_builder.py
- tests/integration/observability/test_phase28_observability_degradation.py
- tests/integration/observability/test_phase28_observability_determinism.py
- tests/integration/observability/test_starving_subject_eats_past_a_hitter_left_behind_through_the_real_kernel.py
- tests/integration/observability/test_starving_wounded_merchant_eats_through_the_real_kernel.py
- tests/integration/observability/test_v1_counts_an_unbacked_hunger_drop_through_the_real_kernel.py
- tests/integration/observability/test_v4_counts_a_forbidden_meal_through_the_real_kernel.py
- tests/integration/pipeline/test_phase5_idempotency.py
- tests/integration/pipeline/test_recovery_gaps.py
- tests/integration/scenarios/test_phase12_perception_attention_scenarios.py
- tests/integration/scenarios/test_phase13_temporal_causal_spatial_memory_scenarios.py
- tests/integration/scenarios/test_phase16_emotion_recovery_habit_scenarios.py
- tests/integration/scenarios/test_phase17_decision_trace_scenarios.py
- tests/integration/scenarios/test_phase18_cognition_hierarchy_e2e.py
- tests/integration/scenarios/test_phase2_self_model_scenarios.py
- tests/integration/scenarios/test_phase3_adventure_decision_scenarios.py
- tests/integration/scenarios/test_phase4_combat_engagement_scenarios.py
- tests/integration/scenarios/test_phase6_progression_conversion_scenarios.py
- tests/integration/scenarios/test_phase7_social_cooperation_scenarios.py
- tests/integration/scenarios/test_phase8_world_emergence_scenarios.py
- tests/integration/world/test_passive_consequences.py
- tests/integration/world/test_phase9_stability.py
- tests/mechanic_scenarios/test_act_proposal_effects_once_through_the_real_tick.py
- tests/mechanic_scenarios/test_decided_flight_holds_and_resolved_goals_do_not_pull.py
- tests/mechanic_scenarios/test_entity_death_authority_boundary.py
- tests/mechanic_scenarios/test_entity_target_navigation_tracks_live_position_through_kernel.py
- tests/mechanic_scenarios/test_forage_loop_wild_food.py
- tests/mechanic_scenarios/test_hazard_same_tick_death_attribution.py
- tests/mechanic_scenarios/test_deep_land_kills_two_kinds_in_the_same_time.py
- tests/mechanic_scenarios/test_losses_sharing_a_tick_end_in_one_death.py
- tests/mechanic_scenarios/test_near_wild_is_survivable_deep_wild_is_not.py
- tests/mechanic_scenarios/test_passive_death_cause_and_rebirth_defeat_lifecycle.py
- tests/mutation/baselines/src_systems_social_appraisal_v1.json
- tests/perf/test_phase28_behavior_observability_overhead.py
- tests/perf/test_phase4_combat_engagement_budget.py
- tests/perf/test_phase5_information_belief_budget.py
- tests/perf/test_phase6_progression_conversion_budget.py
- tests/perf/test_phase7_social_cooperation_budget.py
- tests/perf/test_phase8_world_emergence_budget.py
- tests/simulation_quality/rpg_gate/kernel_positives.yaml
- tests/simulation_quality/rpg_gate/test_v8_fires.py
- tests/tools/test_context_pilot.py
- tests/tools/test_file_names_carry_meaning.py
- tests/tools/test_root_conftest_lazy_src.py
- tests/tools/test_session_launch.py
- tests/unit/api/test_engine_manager.py
- tests/unit/api/test_read_model_cache.py
- tests/unit/api/test_ws_tick_enqueuer.py
- tests/unit/cognition/test_phase2_capability_estimate_service.py
- tests/unit/cognition/test_phase2_knowledge_model_service.py
- tests/unit/cognition/test_phase2_need_interpretation_service.py
- tests/unit/cognition/test_phase2_self_assessment_service.py
- tests/unit/cognition/test_phase2_self_model_phase.py
- tests/unit/combat/test_combat_reward_trace.py
- tests/unit/combat/test_combat_rewards.py
- tests/unit/combat/test_kill_xp_sites.py
- tests/unit/config/test_phase19_observability_feature_flags.py
- tests/unit/content/test_hazard_settings.py
- tests/unit/core/test_root_conftest_registry_isolation.py
- tests/unit/core/test_the_item_code_holds_no_second_table.py
- tests/unit/domains/adventure/test_phase3_adventure_decision_boundary.py
- tests/unit/domains/adventure/test_phase3_adventure_decision_service.py
- tests/unit/domains/adventure/test_phase3_project_switch_routing_guard.py
- tests/unit/domains/adventure/test_phase3_route_families.py
- tests/unit/domains/perception/test_legend_fact_discoverability.py
- tests/unit/domains/perception/test_phase12_attention_focus_service.py
- tests/unit/domains/perception/test_phase12_perception_filter_service.py
- tests/unit/domains/perception/test_phase12_signal_salience_evaluator.py
- tests/unit/domains/progression/test_phase6_conversion_decision_service.py
- tests/unit/domains/progression/test_phase6_conversion_intent_bridge.py
- tests/unit/domains/progression/test_phase6_conversion_option_generator.py
- tests/unit/domains/progression/test_phase6_progression_boundary.py
- tests/unit/domains/progression/test_phase6_progression_events.py
- tests/unit/domains/progression/test_phase6_reward_interpretation_service.py
- tests/unit/domains/progression/test_phase6_reward_ledger_service.py
- tests/unit/domains/world_emergence/test_phase8_dynamic_quest_seed_service.py
- tests/unit/domains/world_emergence/test_phase8_rumor_seed_service.py
- tests/unit/domains/world_emergence/test_phase8_scarcity_model.py
- tests/unit/domains/world_emergence/test_phase8_service_state_pressure.py
- tests/unit/domains/world_emergence/test_phase8_world_emergence_boundary.py
- tests/unit/domains/world_emergence/test_phase8_world_emergence_events.py
- tests/unit/domains/world_emergence/test_phase8_world_event_aggregator.py
- tests/unit/domains/world_emergence/test_phase8_world_opportunity_pressure.py
- tests/unit/domains/world_emergence/test_phase8_world_to_entity_signal_bridge.py
- tests/unit/engine/test_a_finished_objective_gives_no_direction.py
- tests/unit/engine/test_replay_chunks_are_equal_across_hash_seeds.py
- tests/unit/engine/test_replay_chunks_are_reproducible.py
- tests/unit/engine/test_true_map_place_lookups_have_an_allowlist.py
- tests/unit/observability/test_items_that_left_sums_every_stack.py
- tests/unit/progression/test_phase8_progression.py
- tests/unit/social/test_social_phase7.py
- tests/unit/strategic/test_evaluate_project_switch_state_threading_guard.py
- tests/unit/strategic/test_fused_strategic_pass_fast_path_characterisation.py
- tests/unit/tools/test_mechanism_registry_completeness_check.py
- tests/unit/tools/test_nightly_batch_compare.py
- tests/unit/tools/test_nightly_batch_runs.py
- tests/unit/world/test_calamity_intensity_scales_regional_drain.py
- tests/unit/world/test_every_material_item_sells_as_spare.py
- tests/unit/world/test_hazardous_land_kills_by_staying_in_it.py
- tests/unit/world/test_price_comes_from_content.py
- tests/unit/world/test_regional_consequences.py
- tests/unit/world/test_weather.py
- tests/visual_assets/test_v2_terrain_aliases.py

## Completion Summary
Deep land now kills by staying in it (about 3 to 14 hours from full health), not on contact, and hunger that takes the last health on a shared tick no longer leaves a body at 0 HP alive. Not measured: how the change moves survival over many seeds and longer runs; that is left to the daily full-world runs on main.

### Five more cases, 2026-12-23 (rpg-planner-ubuntu, from the R3b trace)
rpg-planner's label: a known defect on main, not caused by R3b. crowded_frontier, 7,200 ticks, GitHub run 51226724297 at 3b57a3401. All are town_council humans who die of NATURAL_TERRAIN in the forest `goblin_camp`, at 30 HP per tick near the end.

| seed | body | tick | why it stood there |
|---|---|---|---|
| 44 | 5 | 1855 | follows its group leader, body 1 |
| 44 | 1 | 1856 | its goal lies west; the tactical reposition steps east |
| 45 | 9 | 4875 | chases body 39 |
| 45 | 10 | 4883 | chases body 39 |
| 49 | 7 | 4992 | chases body 34 |

Seed 43 body 10 (tick 329) dies the same way on main too. Rate: 4 of 8 seeds at that commit, 2 of 16 on main. Fight, follow and reposition steps do not weigh the ground they step on, so a smaller drain alone would not stop them from walking in.

### A whole town lost to the land on main, 2026-12-24 (rpg-planner, from testing-planner's read of CI run 51546643261, head 388c15805; not re-read here)
highland_traverse loses 13 of 13 townspeople on seed 42 and on seed 43: cause HAZARD, kind PHYSICAL, no attacker, highest hunger at death 48. Seed 42: 3 deaths at ticks 57 to 106, 10 at 928 to 1,630. The town is at hazard 0.0; the PHYSICAL regions are mountain_pass_zone (2.5) and river_ford (1.0). Why the people walk or stand there is a separate question (rpg-planner files it). The before and after pair is in the Test Summary.
No authored level changes, highland included: its near_forest at 1.5 comes from the nomadic_herd module, which declares its own region with that id, and is not the one the ruling keeps at 0.0.

### Design ruling, 2026-12-24 (rpg-designer, asked by rpg-planner; permission: owner #1093 8016021588)
The times below are arithmetic, nothing was run. Work starts only after the due-goal-pass fix and guild join C have merged, and lands before the combined SimQ re-pin, as its own PR with the owner's merge. No tuning loop: if the measurement is a surprise, the counts go to rpg-designer before D changes.

- **Shape**: the loss is a share of `max_hp`. r = level x (1 + calamity) x 1.5 if MIASMA x max_hp / D HP per tick; HP lost on tick t = floor((t + 1) x r) - floor(t x r), with t = world tick + entity id. No new state; the world tick, not the life-due ordinal. Do not round a period per HP as starvation does.
- **D = 1200 ticks** (12 hours at level 1.0 before healing), one value in `data/`, load check D > 0. No authored level changes. `near_forest` stays 0.0 and `bandit_road` stays 0.
- **Natural healing keeps running.** Time to death from full health: 1 / (level/D - 1/9600) ticks awake, 1 / (level/D - 1/4800) resting.

| level | awake | resting |
|---|---|---|
| 1.0 | 1371 | 1600 |
| 2.0 | 640 | 686 |
| 3.0 | 417 | 436 |
| 4.0 | 310 | 320 |

- **Side effect to state in the Bible**: levels up to 0.125 are out-healed by an awake, unweakened body; the old cut to zero below level 0.1 goes away (trauma growth raises levels in 0.01 steps).

**Docs that change in the same PR**
- Bible ch05 Hazard Impacts and ENV-08: the "smallest nonzero level kills" sentences become false. The ENV-08 rule text stands and now reads as staying there, not as a short visit.
- Divergence 2.92: a dated note, value not reopened. Divergence 2.30: a pointer to the new entry. A new divergence entry. WORLD-029 and WORLD-060 (both P0): new evidence.

**Tests**
- New: time to death per level 1.0 to 4.0, for a small and a large `max_hp`, within 5% of the formula; an enduring faction takes 0; the D > 0 load check.
- SPC-S16 control arm (`test_near_wild_is_survivable_deep_wild_is_not.py`): restated, not loosened. The same worker walks into `deep_forest` and stays; it dies of HAZARD inside it within the computed time. New arm: a there-and-back visit costs health and does not kill a healthy body. The scenario text changes the same way.
- `test_calamity_intensity_scales_regional_drain.py`: restated as the total over a window, same (1 + calamity) scaling.

**PR body and merge ask**
- Deep land now kills by staying (3 to 14 hours), not on contact.
- Some deaths move from HAZARD to combat or hunger, and townspeople can gather in deep land.
- Count HAZARD deaths whose last task was REST or SLEEP; if that is common it is its own ticket.
- The SimQ world-dynamics pillar is expected to move (`hazard_drain_applied` fires less often).
