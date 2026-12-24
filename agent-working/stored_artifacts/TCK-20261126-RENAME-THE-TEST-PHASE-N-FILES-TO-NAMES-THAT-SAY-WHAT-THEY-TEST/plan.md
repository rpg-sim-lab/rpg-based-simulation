---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261126-RENAME-THE-TEST-PHASE-N-FILES-TO-NAMES-THAT-SAY-WHAT-THEY-TEST
artifact_type: plan
date: 2026-12-24
tags: []
---

# Plan: TCK-20261126-RENAME-THE-TEST-PHASE-N-FILES-TO-NAMES-THAT-SAY-WHAT-THEY-TEST

Written by agent-working-implementer-u24-2, 2026-12-24, on loan to testing-planner (#1093 8015742335, 8019519134). Read-only step; nothing renamed yet. Base: origin/main d95a7f16c.

## 1. List

`KNOWN_OFFENDERS` has 199 files; all exist, none is missing from disk. 191 are `test_phase<N>_*`, 8 are other bare codes. unit 133, integration 43, perf 9, architecture 5, docs 3, certification 2, api 1, simq 1, tools 1, visual_assets 1.

## 2. References outside history

- **src/ (stays out):** `tests/architecture/test_phase18_import_boundaries.py`, named in comments of src/core/social_constants.py, src/domains/campaigns/orchestrator.py, src/domains/combat_engagement/phase.py, src/observability/extraction/combat.py. data/ and config/: none.
- **Owner merge (docs/parity_ledger, docs/engine):** 33 files, batches 7 and 8. docs/mechanics: none.
- **Store-flip branch (13711cc85):** none of the 199 is in its 21 files or named inside them.
- **Globs, not caught by name:** `tests/certification/test_phase*.py` in tools/gate_checks/test_scope_coverage_static.py:159 (comment) and .claude/agents/test-scoper.md:97; both need new wording with the certification renames.
- **Real list of paths in code:** codebase/reports/code_health_impact.py (4 names). tools/test_architecture/slow_known_reds.yaml, .github/, Makefile, pyproject.toml: none.
- **Recorded data, leave as is (my proposal):** tests/tools/fixtures/delivery_route_replay.jsonl, tests/tools/fixtures/kgmcp_phase4_direct_tool_comparison_results.json, tests/mutation/baselines/src_systems_social_appraisal_v1.json.
- **agent-working:** open todo tickets, a staging artifact and handover-transit copies name some files; I would leave them.

Every referencing file (lines, files named):

- .agents/skills/observability/SKILL.md (2 lines, 2 files)
- .claude/skills/observability/SKILL.md (2 lines, 2 files)
- .claude/workflows/implement-ticket.js (1 lines, 1 files)
- agent-working/handover-transit/u24desktop-Virtual-Machine/files/memory/feedback_no_process_labels_in_identifiers.md.txt (3 lines, 2 files)
- agent-working/handover-transit/u24desktop-Virtual-Machine/files/memory/project_batch_c_ci_line_pin_conflict_heads_up.md.txt (2 lines, 1 files)
- agent-working/staging_artifacts/TCK-20261109-M1-THE-HERO-IS-WORK-AND-THE-GUILD-IS-MEMBERSHIP/investigation.md (1 lines, 1 files)
- agent-working/tickets/inprogress/TCK-20261211-SIMQ-SEES-BIRTH-DEATH-HUNGER-AND-A-BODY-STUCK-AT-MAX-HUNGER.md (1 lines, 1 files)
- agent-working/tickets/todos/TCK-20260913-WAREHOUSE-INGESTION-NEVER-AUTOMATED-SEARCH-API-EMPTY-IN-PRACTICE.md (1 lines, 1 files)
- agent-working/tickets/todos/TCK-20261020-V4-DIET-BREACH-EXAMPLES-NAME-THE-EATER.md (1 lines, 1 files)
- agent-working/tickets/todos/TCK-20261101-A-LODGER-OFFERS-AND-ACCEPTS-RECRUIT-CONTRACTS.md (1 lines, 1 files)
- agent-working/tickets/todos/TCK-20261117-TEST-FIXTURES-DECLARE-A-SPECIES-THROUGH-A-HELPER-AND-THE-BUILDER-DEFAULT-GOES.md (1 lines, 1 files)
- agent-working/tickets/todos/TCK-20261122-THE-GATE-ATTACK-AND-UNEATEN-KILL-ROWS-SPLIT-VICTIMS-INTO-PEOPLE-AND-NON-PEOPLE.md (2 lines, 1 files)
- agent-working/tickets/todos/TCK-20261126-RENAME-THE-TEST-PHASE-N-FILES-TO-NAMES-THAT-SAY-WHAT-THEY-TEST.md (8 lines, 8 files)
- agent-working/tickets/todos/TCK-20261222-DUCKDB-CRASHES-THE-INTERPRETER-INSIDE-A-LARGE-UNIT-TEST-GROUP.md (2 lines, 1 files)
- agent-working/tickets/todos/TCK-20261222-THE-DUCKDB-TESTS-FAIL-ON-AND-OFF-AT-THE-4-GB-ADDRESS-SPACE-CAP.md (1 lines, 1 files)
- codebase/reports/code_health_impact.py (4 lines, 4 files)
- codebase/structure/importlinter.toml (1 lines, 1 files)
- docs/architecture/rollout_flag_decisions_m1.md (2 lines, 2 files)
- docs/audits/D10_test_coverage.md (2 lines, 2 files)
- docs/audits/D14_coupling_depth.md (2 lines, 1 files)
- docs/audits/D24_codebase_health_observatory.md (7 lines, 2 files)
- docs/brainstorm/agent-working-design/ai_first_architecture_maturity_review.html (2 lines, 2 files)
- docs/cognition/capability_and_knowledge_contract.md (3 lines, 3 files)
- docs/cognition/need_interpretation_contract.md (2 lines, 2 files)
- docs/cognition/self_model_contract.md (2 lines, 2 files)
- docs/compliance/checklist.md (27 lines, 3 files)
- docs/core/update_intents.md (2 lines, 2 files)
- docs/engine/contracts/substrate_baseline_contract.md (1 lines, 1 files)
- docs/engine/performance_contract.md (4 lines, 3 files)
- docs/guidelines/intentional_divergences.md (12 lines, 10 files)
- docs/guides/observability.md (2 lines, 2 files)
- docs/observability/decision_trace_contract.md (1 lines, 1 files)
- docs/parity_ledger/combat_movement.yaml (2 lines, 2 files)
- docs/parity_ledger/infrastructure.yaml (23 lines, 12 files)
- docs/parity_ledger/progression.yaml (2 lines, 2 files)
- docs/parity_ledger/social_narrative.yaml (8 lines, 5 files)
- docs/parity_ledger/strategic_cognition.yaml (8 lines, 8 files)
- docs/parity_ledger/substrate.yaml (4 lines, 1 files)
- docs/parity_ledger/world_dynamics.yaml (3 lines, 2 files)
- docs/performance/gate_conformance.yaml (10 lines, 8 files)
- docs/performance/hash_callsite_inventory.json (3 lines, 2 files)
- docs/performance/hash_callsite_inventory.md (2 lines, 2 files)
- docs/performance/performance_clause_inventory.md (18 lines, 10 files)
- docs/plans/agent_infrastructure/ai_first_hardening_epics/guardrail_enforcement_epic.md (3 lines, 2 files)
- docs/plans/agent_infrastructure/reachability_verification_findings.md (2 lines, 1 files)
- docs/plans/architecture/conformance_suite_design.md (1 lines, 1 files)
- docs/plans/archive/architecture_boundary_hardening_epic.md (6 lines, 2 files)
- docs/plans/archive/architecture_resilience_remediation_roadmap.md (2 lines, 2 files)
- docs/plans/codebase_health/handoffs/handoff_to_testing.md (2 lines, 2 files)
- docs/plans/codebase_health/python_code_craft_m5_structure_ticket_brief.md (2 lines, 2 files)
- docs/plans/codebase_health/python_code_craft_roadmap.md (2 lines, 2 files)
- docs/plans/deferred_tuning_decisions_register.md (1 lines, 1 files)
- docs/plans/design_enhancement/performance_optimization/system_design_terms_and_concepts.md (1 lines, 1 files)
- docs/plans/test_architecture/reference/rpg_gate_baseline_format.md (2 lines, 1 files)
- docs/simulation/belief_and_detour_contract.md (1 lines, 1 files)
- docs/simulation/domains/commitment_contract.md (5 lines, 5 files)
- docs/simulation/domains/emotion_contract.md (6 lines, 6 files)
- docs/simulation/domains/perception_contract.md (5 lines, 5 files)
- docs/simulation/domains/time_contract.md (1 lines, 1 files)
- docs/simulation/social_systems_contract.md (1 lines, 1 files)
- docs/simulation_quality/quality_scoring_contract.md (1 lines, 1 files)
- docs/testing/observability_coverage.md (26 lines, 26 files)
- docs/testing/requirement_traceability.md (1 lines, 1 files)
- docs/world/home_exile_refugee_contract.md (1 lines, 1 files)
- docs/world/opportunity_providers_contract.md (1 lines, 1 files)
- experiments/loop/PROPOSAL.md (1 lines, 1 files)
- registries/capability_envelope_registry.jsonl (1 lines, 1 files)
- registries/mechanisms.yaml (1 lines, 1 files)
- src/core/social_constants.py (1 lines, 1 files)
- src/domains/campaigns/orchestrator.py (1 lines, 1 files)
- src/domains/combat_engagement/phase.py (1 lines, 1 files)
- src/observability/extraction/combat.py (1 lines, 1 files)
- tests/api/test_inert_route_gating.py (1 lines, 1 files)
- tests/architecture/test_faction_mutation_write_paths.py (1 lines, 1 files)
- tests/architecture/test_phase19_observability_boundaries.py (1 lines, 1 files)
- tests/architecture/test_rendering_zero_new_dependency_guard.py (1 lines, 1 files)
- tests/certification/test_phase10_enhanced_determinism_parity.py (2 lines, 1 files)
- tests/integration/domains/adventure/test_phase3_adventure_decision_phase.py (1 lines, 1 files)
- tests/integration/domains/combat_engagement/test_phase4_combat_engagement_phase.py (1 lines, 1 files)
- tests/integration/domains/cooperation/test_phase7_cooperation_phase.py (1 lines, 1 files)
- tests/integration/domains/information/test_phase5_branch_b_realworld.py (1 lines, 1 files)
- tests/integration/domains/information/test_phase5_information_belief_phase.py (1 lines, 1 files)
- tests/integration/domains/progression/test_phase6_progression_conversion_phase.py (1 lines, 1 files)
- tests/integration/domains/world_emergence/test_phase8_world_emergence_phase.py (1 lines, 1 files)
- tests/integration/kernel/test_phase10_replay.py (1 lines, 1 files)
- tests/integration/observability/test_gate_validity_checks_fire_through_the_real_kernel.py (1 lines, 1 files)
- tests/integration/scenarios/test_phase2_self_model_scenarios.py (1 lines, 1 files)
- tests/integration/scenarios/test_phase3_adventure_decision_scenarios.py (1 lines, 1 files)
- tests/integration/scenarios/test_phase4_combat_engagement_scenarios.py (1 lines, 1 files)
- tests/integration/scenarios/test_phase5_information_belief_scenarios.py (1 lines, 1 files)
- tests/integration/scenarios/test_phase6_progression_conversion_scenarios.py (1 lines, 1 files)
- tests/integration/scenarios/test_phase7_social_cooperation_scenarios.py (1 lines, 1 files)
- tests/integration/scenarios/test_phase8_world_emergence_scenarios.py (1 lines, 1 files)
- tests/integration/test_scenario_feature_flag_defaults.py (1 lines, 1 files)
- tests/integration/world/test_phase9_stability.py (1 lines, 1 files)
- tests/mutation/baselines/src_systems_social_appraisal_v1.json (9 lines, 3 files)
- tests/perf/test_phase2_self_model_budget.py (1 lines, 1 files)
- tests/perf/test_phase3_adventure_decision_budget.py (1 lines, 1 files)
- tests/perf/test_phase4_combat_engagement_budget.py (1 lines, 1 files)
- tests/perf/test_phase5_information_belief_budget.py (1 lines, 1 files)
- tests/perf/test_phase6_progression_conversion_budget.py (1 lines, 1 files)
- tests/perf/test_phase7_social_cooperation_budget.py (1 lines, 1 files)
- tests/perf/test_phase8_world_emergence_budget.py (1 lines, 1 files)
- tests/simulation_quality/rpg_gate/kernel_positives.yaml (2 lines, 2 files)
- tests/tools/fixtures/delivery_route_replay.jsonl (3 lines, 3 files)
- tests/tools/fixtures/kgmcp_phase4_direct_tool_comparison_results.json (2 lines, 2 files)
- tests/tools/test_current_run_sidecar_orchestrator.py (1 lines, 1 files)
- tests/tools/test_doc_staleness_gate_wiring.py (1 lines, 1 files)
- tests/tools/test_monitoring_bypass_fix.py (1 lines, 1 files)
- tests/tools/test_phase_prompts_gate_preconditions.py (2 lines, 1 files)
- tests/tools/test_scope_orphan_fix.py (1 lines, 1 files)
- tests/unit/cognition/test_phase2_capability_estimate_service.py (1 lines, 1 files)
- tests/unit/cognition/test_phase2_knowledge_model_service.py (1 lines, 1 files)
- tests/unit/cognition/test_phase2_need_interpretation_service.py (1 lines, 1 files)
- tests/unit/cognition/test_phase2_self_assessment_service.py (1 lines, 1 files)
- tests/unit/cognition/test_phase2_self_model_phase.py (1 lines, 1 files)
- tests/unit/domains/adventure/test_phase3_adventure_decision_boundary.py (1 lines, 1 files)
- tests/unit/domains/adventure/test_phase3_adventure_decision_service.py (1 lines, 1 files)
- tests/unit/domains/adventure/test_phase3_objective_intent_resolver.py (1 lines, 1 files)
- tests/unit/domains/adventure/test_phase3_project_switch_routing_guard.py (1 lines, 1 files)
- tests/unit/domains/adventure/test_phase3_route_families.py (1 lines, 1 files)
- tests/unit/domains/adventure/test_phase3_route_generator.py (1 lines, 1 files)
- tests/unit/domains/adventure/test_phase3_route_scoring.py (1 lines, 1 files)
- tests/unit/domains/combat_engagement/test_phase4_combat_engagement_boundary.py (1 lines, 1 files)
- tests/unit/domains/combat_engagement/test_phase4_combat_engagement_events.py (1 lines, 1 files)
- tests/unit/domains/combat_engagement/test_phase4_combat_learning.py (1 lines, 1 files)
- tests/unit/domains/combat_engagement/test_phase4_combat_postures.py (1 lines, 1 files)
- tests/unit/domains/combat_engagement/test_phase4_combat_reassessment.py (1 lines, 1 files)
- tests/unit/domains/combat_engagement/test_phase4_engagement_risk.py (1 lines, 1 files)
- tests/unit/domains/combat_engagement/test_phase4_opponent_perception.py (1 lines, 1 files)
- tests/unit/domains/combat_engagement/test_phase4_posture_selector.py (1 lines, 1 files)
- tests/unit/domains/combat_engagement/test_phase4_posture_to_intent.py (1 lines, 1 files)
- tests/unit/domains/combat_engagement/test_phase4_self_combat_estimate.py (1 lines, 1 files)
- tests/unit/domains/cooperation/test_phase7_cooperation_boundary.py (1 lines, 1 files)
- tests/unit/domains/cooperation/test_phase7_cooperation_decision_service.py (1 lines, 1 files)
- tests/unit/domains/cooperation/test_phase7_cooperation_events.py (1 lines, 1 files)
- tests/unit/domains/cooperation/test_phase7_cooperation_intent_bridge.py (1 lines, 1 files)
- tests/unit/domains/cooperation/test_phase7_cooperation_learning.py (1 lines, 1 files)
- tests/unit/domains/cooperation/test_phase7_cooperation_postures.py (1 lines, 1 files)
- tests/unit/domains/cooperation/test_phase7_help_need_evaluator.py (1 lines, 1 files)
- tests/unit/domains/cooperation/test_phase7_partner_candidate_provider.py (1 lines, 1 files)
- tests/unit/domains/cooperation/test_phase7_partner_fit_evaluator.py (1 lines, 1 files)
- tests/unit/domains/cooperation/test_phase7_party_cohesion_service.py (1 lines, 1 files)
- tests/unit/domains/cooperation/test_phase7_party_objective_alignment.py (1 lines, 1 files)
- tests/unit/domains/information/test_phase5_belief_contradiction.py (1 lines, 1 files)
- tests/unit/domains/information/test_phase5_belief_route_impact.py (1 lines, 1 files)
- tests/unit/domains/information/test_phase5_information_assimilation.py (1 lines, 1 files)
- tests/unit/domains/information/test_phase5_information_belief_phase.py (1 lines, 1 files)
- tests/unit/domains/information/test_phase5_information_boundary.py (1 lines, 1 files)
- tests/unit/domains/information/test_phase5_information_events.py (1 lines, 1 files)
- tests/unit/domains/information/test_phase5_information_intent_resolver.py (1 lines, 1 files)
- tests/unit/domains/information/test_phase5_information_query_router.py (1 lines, 1 files)
- tests/unit/domains/information/test_phase5_information_response_normalizer.py (1 lines, 1 files)
- tests/unit/domains/information/test_phase5_information_source_profile.py (1 lines, 1 files)
- tests/unit/domains/information/test_phase5_observation_belief_bridge.py (1 lines, 1 files)
- tests/unit/domains/information/test_phase5_source_trust_update.py (1 lines, 1 files)
- tests/unit/domains/perception/test_legend_fact_discoverability.py (1 lines, 1 files)
- tests/unit/domains/progression/test_phase6_conversion_decision_service.py (1 lines, 1 files)
- tests/unit/domains/progression/test_phase6_conversion_intent_bridge.py (1 lines, 1 files)
- tests/unit/domains/progression/test_phase6_conversion_option_generator.py (1 lines, 1 files)
- tests/unit/domains/progression/test_phase6_growth_gap_evaluator.py (1 lines, 1 files)
- tests/unit/domains/progression/test_phase6_possession_understanding_service.py (1 lines, 1 files)
- tests/unit/domains/progression/test_phase6_progression_boundary.py (1 lines, 1 files)
- tests/unit/domains/progression/test_phase6_progression_events.py (1 lines, 1 files)
- tests/unit/domains/progression/test_phase6_reward_interpretation_service.py (1 lines, 1 files)
- tests/unit/domains/progression/test_phase6_reward_ledger_service.py (1 lines, 1 files)
- tests/unit/domains/world_emergence/test_phase8_dynamic_quest_seed_service.py (1 lines, 1 files)
- tests/unit/domains/world_emergence/test_phase8_regional_pressure_model.py (1 lines, 1 files)
- tests/unit/domains/world_emergence/test_phase8_rumor_seed_service.py (1 lines, 1 files)
- tests/unit/domains/world_emergence/test_phase8_scarcity_model.py (1 lines, 1 files)
- tests/unit/domains/world_emergence/test_phase8_service_state_pressure.py (1 lines, 1 files)
- tests/unit/domains/world_emergence/test_phase8_world_emergence_boundary.py (1 lines, 1 files)
- tests/unit/domains/world_emergence/test_phase8_world_emergence_events.py (1 lines, 1 files)
- tests/unit/domains/world_emergence/test_phase8_world_event_aggregator.py (1 lines, 1 files)
- tests/unit/domains/world_emergence/test_phase8_world_opportunity_pressure.py (1 lines, 1 files)
- tests/unit/domains/world_emergence/test_phase8_world_to_entity_signal_bridge.py (1 lines, 1 files)
- tests/unit/entity/test_phase2_self_model_components.py (1 lines, 1 files)
- tests/unit/entity/test_phase6_possession_understanding_component.py (1 lines, 1 files)
- tests/unit/entity/test_phase6_reward_ledger_component.py (1 lines, 1 files)
- tests/unit/progression/test_phase8_progression.py (1 lines, 1 files)
- tests/unit/strategic/test_evaluate_project_switch_state_threading_guard.py (1 lines, 1 files)

## 3. Batches

| batch | files | ref lines | what |
|---|---|---|---|
| 1 | 28 | 7 | zero and low reference dirs |
| 2 | 28 | 24 | tests/unit/observability/**, unit/domains/{commitment,time} |
| 3 | 28 | 28 | tests/unit/domains/{combat_engagement,cooperation,information} |
| 4 | 28 | 41 | tests/unit/domains/{progression,world_emergence,adventure,perception}, unit/cognition |
| 5 | 27 | 38 | tests/integration/{observability,scenarios,campaigns} |
| 6 | 25 | 72 | the rest: api, architecture, certification, perf, other integration and unit dirs, simq, visual_assets |
| 7 (owner merge) | 16 | 99 | named in docs/parity_ledger or docs/engine, part 1 |
| 8 (owner merge) | 17 | 48 | same, part 2 |
| 9 | 1 | 1 | role_fit_evaluator: mechanisms.yaml line, after the RPG branches land |

Total 198 + 1 left out (named in src/) = 199.

### Batch 1

| old | new | other edits |
|---|---|---|
| tests/integration/domains/memory/test_phase13_memory_update_phase.py | test_memory_update_phase.py |  |
| tests/unit/combat/test_phase5_combat_legality.py | test_combat_target_legality.py |  |
| tests/unit/domains/campaigns/test_phase9_behavior_change_proof_detector.py | test_behavior_change_proof_detector.py |  |
| tests/unit/domains/campaigns/test_phase9_campaign_report_generator.py | test_campaign_report_generator.py |  |
| tests/unit/domains/campaigns/test_phase9_campaign_spec.py | test_campaign_spec_loader.py |  |
| tests/unit/domains/campaigns/test_phase9_forbidden_behavior_detector.py | test_forbidden_behavior_detector.py |  |
| tests/unit/domains/campaigns/test_phase9_life_arc_classifier.py | test_life_arc_classifier.py |  |
| tests/unit/domains/campaigns/test_phase9_route_diversity_analyzer.py | test_route_diversity_analyzer.py |  |
| tests/unit/domains/emotion/test_phase16_emotion_update_service.py | test_emotion_update_service.py | docs/simulation/domains/emotion_contract.md |
| tests/unit/domains/emotion/test_phase16_emotional_model.py | test_emotional_model.py | docs/simulation/domains/emotion_contract.md |
| tests/unit/domains/emotion/test_phase16_habit_bias_service.py | test_habit_bias_service.py | docs/simulation/domains/emotion_contract.md |
| tests/unit/domains/emotion/test_phase16_habit_memory_model.py | test_habit_memory_model.py |  |
| tests/unit/domains/emotion/test_phase16_opportunity_cost_evaluator.py | test_opportunity_cost_evaluator.py |  |
| tests/unit/domains/emotion/test_phase16_recovery_readiness_service.py | test_recovery_readiness_service.py | docs/simulation/domains/emotion_contract.md |
| tests/unit/domains/emotion/test_phase16_recovery_state_model.py | test_recovery_state_model.py |  |
| tests/unit/domains/memory/test_phase13_causal_attribution_service.py | test_causal_attribution_service.py |  |
| tests/unit/domains/memory/test_phase13_spatial_memory_update_service.py | test_spatial_memory_update_service.py |  |
| tests/unit/domains/motivation/test_phase14_motivation_models.py | test_role_fit_preference_serialization.py |  |
| tests/unit/entity/test_phase11_cognition_model_schema.py | test_cognition_model_schema.py |  |
| tests/unit/entity/test_phase12_perception_model.py | test_perception_model.py |  |
| tests/unit/entity/test_phase13_temporal_model.py | test_temporal_and_causal_memory_models.py |  |
| tests/unit/entity/test_phase2_self_model_components.py | test_self_model_component_schema.py | own docstring |
| tests/unit/entity/test_phase6_possession_understanding_component.py | test_possession_understanding_component.py | own docstring |
| tests/unit/entity/test_phase6_reward_ledger_component.py | test_reward_ledger_component.py | own docstring |
| tests/unit/observability/performance/test_phase20_metric_window_extension.py | test_metric_window_phase_timing_fields.py |  |
| tests/unit/observability/performance/test_phase20_phase_profiler.py | test_phase_timing_profiler.py |  |
| tests/unit/strategic/test_phase6_strategic_cognition.py | test_blocker_detour_and_resumption.py |  |
| tests/unit/views/test_phase17_derived_readiness_views.py | test_derived_readiness_views.py |  |

### Batch 2 files

- tests/unit/domains/commitment/test_phase15_commitment_pressure.py
- tests/unit/domains/commitment/test_phase15_reputation_update.py
- tests/unit/domains/commitment/test_phase15_route_impact.py
- tests/unit/domains/time/test_phase13_temporal_pressure_service.py
- tests/unit/observability/behavior/test_phase22_behavior_event_model.py
- tests/unit/observability/behavior/test_phase22_behavior_event_normalizer.py
- tests/unit/observability/behavior/test_phase23_behavior_episode_model.py
- tests/unit/observability/behavior/test_phase23_behavior_timeline_store.py
- tests/unit/observability/behavior/test_phase23_episode_detector.py
- tests/unit/observability/behavior/test_phase24_behavior_metric_window.py
- tests/unit/observability/behavior/test_phase24_behavior_metrics_aggregator.py
- tests/unit/observability/behavior/test_phase25_behavior_insight_generator.py
- tests/unit/observability/behavior/test_phase25_behavior_pattern_detectors.py
- tests/unit/observability/behavior/test_phase26_cohort_analyzer.py
- tests/unit/observability/behavior/test_phase26_entity_behavior_scorecard.py
- tests/unit/observability/behavior/test_phase26_run_behavior_comparison.py
- tests/unit/observability/behavior/test_phase26_run_behavior_scorecard.py
- tests/unit/observability/budget/test_phase28_observability_budget_profile.py
- tests/unit/observability/budget/test_phase28_sampling_policy.py
- tests/unit/observability/reporting/test_phase27_behavior_artifact_paths.py
- tests/unit/observability/stream/test_phase21_bounded_observability_queue.py
- tests/unit/observability/test_phase17_causality_chain_reporter.py
- tests/unit/observability/test_phase17_decision_trace_contract.py
- tests/unit/observability/test_phase17_decision_trace_validator.py
- tests/unit/observability/test_phase8_m46_m47_m48.py
- tests/unit/observability/test_phase9_mining.py
- tests/unit/observability/warehouse/test_phase24_behavior_metric_ingestion.py
- tests/unit/observability/warehouse/test_phase27_behavior_warehouse_schema.py

### Batch 3 files

- tests/unit/domains/combat_engagement/test_phase4_combat_engagement_boundary.py
- tests/unit/domains/combat_engagement/test_phase4_combat_engagement_events.py
- tests/unit/domains/combat_engagement/test_phase4_combat_learning.py
- tests/unit/domains/combat_engagement/test_phase4_combat_postures.py
- tests/unit/domains/combat_engagement/test_phase4_combat_reassessment.py
- tests/unit/domains/combat_engagement/test_phase4_engagement_risk.py
- tests/unit/domains/combat_engagement/test_phase4_posture_selector.py
- tests/unit/domains/combat_engagement/test_phase4_posture_to_intent.py
- tests/unit/domains/combat_engagement/test_phase4_self_combat_estimate.py
- tests/unit/domains/cooperation/test_phase7_cooperation_boundary.py
- tests/unit/domains/cooperation/test_phase7_cooperation_events.py
- tests/unit/domains/cooperation/test_phase7_cooperation_intent_bridge.py
- tests/unit/domains/cooperation/test_phase7_cooperation_learning.py
- tests/unit/domains/cooperation/test_phase7_cooperation_postures.py
- tests/unit/domains/cooperation/test_phase7_help_need_evaluator.py
- tests/unit/domains/cooperation/test_phase7_partner_candidate_provider.py
- tests/unit/domains/cooperation/test_phase7_partner_fit_evaluator.py
- tests/unit/domains/cooperation/test_phase7_party_cohesion_service.py
- tests/unit/domains/cooperation/test_phase7_party_objective_alignment.py
- tests/unit/domains/information/test_phase5_belief_route_impact.py
- tests/unit/domains/information/test_phase5_information_assimilation.py
- tests/unit/domains/information/test_phase5_information_boundary.py
- tests/unit/domains/information/test_phase5_information_events.py
- tests/unit/domains/information/test_phase5_information_query_router.py
- tests/unit/domains/information/test_phase5_information_response_normalizer.py
- tests/unit/domains/information/test_phase5_information_source_profile.py
- tests/unit/domains/information/test_phase5_observation_belief_bridge.py
- tests/unit/domains/information/test_phase5_source_trust_update.py

### Batch 4 files

- tests/unit/cognition/test_phase2_capability_estimate_service.py
- tests/unit/cognition/test_phase2_knowledge_model_service.py
- tests/unit/cognition/test_phase2_need_interpretation_service.py
- tests/unit/cognition/test_phase2_self_assessment_service.py
- tests/unit/cognition/test_phase2_self_model_phase.py
- tests/unit/domains/adventure/test_phase3_adventure_decision_boundary.py
- tests/unit/domains/adventure/test_phase3_adventure_decision_service.py
- tests/unit/domains/adventure/test_phase3_project_switch_routing_guard.py
- tests/unit/domains/adventure/test_phase3_route_families.py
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

### Batch 5 files

- tests/integration/campaigns/test_phase9_campaign_runner.py
- tests/integration/campaigns/test_phase9_life_arc_campaigns.py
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
- tests/integration/observability/test_v1_counts_an_unbacked_hunger_drop_through_the_real_kernel.py
- tests/integration/observability/test_v4_counts_a_forbidden_meal_through_the_real_kernel.py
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

### Batch 6 files

- tests/api/test_phase27_behavior_query_api.py
- tests/architecture/test_phase18_cognition_migration_linter.py
- tests/architecture/test_phase19_hot_path_safety_contract.py
- tests/architecture/test_phase19_observability_boundaries.py
- tests/architecture/test_phase19_off_mode_imports_none_of_the_four.py
- tests/certification/test_phase10_enhanced_determinism_parity.py
- tests/certification/test_phase28_behavior_observability_rollout_gate.py
- tests/integration/domains/combat_engagement/test_phase4_combat_engagement_phase.py
- tests/integration/domains/cooperation/test_phase7_cooperation_phase.py
- tests/integration/domains/progression/test_phase6_progression_conversion_phase.py
- tests/integration/domains/world_emergence/test_phase8_world_emergence_phase.py
- tests/integration/kernel/test_phase10_replay.py
- tests/integration/pipeline/test_phase5_idempotency.py
- tests/integration/world/test_phase9_stability.py
- tests/perf/test_phase28_behavior_observability_overhead.py
- tests/perf/test_phase4_combat_engagement_budget.py
- tests/perf/test_phase5_information_belief_budget.py
- tests/perf/test_phase6_progression_conversion_budget.py
- tests/perf/test_phase7_social_cooperation_budget.py
- tests/perf/test_phase8_world_emergence_budget.py
- tests/simulation_quality/rpg_gate/test_v8_fires.py
- tests/unit/config/test_phase19_observability_feature_flags.py
- tests/unit/progression/test_phase8_progression.py
- tests/unit/social/test_social_phase7.py
- tests/visual_assets/test_v2_terrain_aliases.py

### Batch 7 (owner merge) files

- tests/docs/test_phase4_direct_tool_comparison_doc.py
- tests/docs/test_phase4_workflow_recommendation_doc.py
- tests/docs/test_phase5_repeated_demand_measurement_doc.py
- tests/integration/domains/adventure/test_phase3_adventure_decision_phase.py
- tests/integration/domains/information/test_phase5_branch_b_realworld.py
- tests/integration/domains/perception/test_phase12_perception_phase.py
- tests/integration/kernel/test_phase2_determinism.py
- tests/integration/kernel/test_substrate_freeze_m1.py
- tests/integration/scenarios/test_phase15_commitment_reputation_scenarios.py
- tests/integration/scenarios/test_phase5_information_belief_scenarios.py
- tests/perf/test_phase2_self_model_budget.py
- tests/perf/test_phase3_adventure_decision_budget.py
- tests/perf/test_phase9_campaign_semantic_budget.py
- tests/tools/test_step0_ts_orchestrator.py
- tests/unit/combat/test_phase5_negative_cases.py
- tests/unit/config/test_phase10_feature_flags.py

### Batch 8 (owner merge) files

- tests/unit/domains/adventure/test_phase3_objective_intent_resolver.py
- tests/unit/domains/adventure/test_phase3_route_generator.py
- tests/unit/domains/adventure/test_phase3_route_scoring.py
- tests/unit/domains/campaigns/test_phase9_semantic_campaign_scorecard.py
- tests/unit/domains/combat_engagement/test_phase4_opponent_perception.py
- tests/unit/domains/commitment/test_phase15_abandonment_evaluator.py
- tests/unit/domains/cooperation/test_phase7_cooperation_decision_service.py
- tests/unit/domains/information/test_phase5_belief_contradiction.py
- tests/unit/domains/information/test_phase5_information_belief_phase.py
- tests/integration/domains/information/test_phase5_information_belief_phase.py
- tests/unit/domains/information/test_phase5_information_intent_resolver.py
- tests/unit/domains/progression/test_phase6_growth_gap_evaluator.py
- tests/unit/domains/progression/test_phase6_possession_understanding_service.py
- tests/unit/domains/world_emergence/test_phase8_regional_pressure_model.py
- tests/unit/domains/world_emergence/test_phase8_trauma_concern_bridge.py
- tests/unit/movement/test_phase4_movement.py
- tests/unit/social/test_contract_lifecycle_phase7.py

### Batch 9 files

- tests/unit/domains/motivation/test_phase14_role_fit_evaluator.py

## 4. Overlap with batch 1

Open PRs 1268, 1259, 1257, 1201, 1197, 1196: none touches a batch 1 file or a file batch 1 edits. Worktrees: none changes a batch 1 file. Seven RPG worktrees change registries/mechanisms.yaml (rpg-3, rpg-planner, cause-record, kind-experience-kit, power-bands, power-bands-callers, town-defence), so role_fit_evaluator moved to batch 9.

## Correction (testing-planner review of 431101f88, 2026-12-24)

`tests/integration/domains/information/test_phase5_information_belief_phase.py` moved from batch 1 to batch 8: docs/parity_ledger/infrastructure.yaml cites it, so it is an owner merge. Its reference lines were lost because the scan keyed references by file stem, and the unit file of the same base name overwrote its entry. Match on the full path. In batch 8 the two files need different new names (for example the integration one ends `_through_the_pipeline`).

## Approval and grouping (testing-planner, 2026-12-24)

PR 1: batches 1-3. PR 2: batches 4-6. PR 3: batches 7-8 (owner merge). Batch 9 and the src-named file stay in KNOWN_OFFENDERS; testing-planner arranges them with rpg-planner after M1 closes, no ticket.

### Batch 2 name table

| old | new |
|---|---|
| tests/unit/domains/commitment/test_phase15_commitment_pressure.py | test_commitment_entry_serialization.py |
| tests/unit/domains/commitment/test_phase15_reputation_update.py | test_reputation_update_service.py |
| tests/unit/domains/commitment/test_phase15_route_impact.py | test_commitment_route_impact.py |
| tests/unit/domains/time/test_phase13_temporal_pressure_service.py | test_temporal_pressure_service.py |
| tests/unit/observability/behavior/test_phase22_behavior_event_model.py | test_behavior_event_model.py |
| tests/unit/observability/behavior/test_phase22_behavior_event_normalizer.py | test_behavior_event_normalizer.py |
| tests/unit/observability/behavior/test_phase23_behavior_episode_model.py | test_behavior_episode_model.py |
| tests/unit/observability/behavior/test_phase23_behavior_timeline_store.py | test_behavior_timeline_store.py |
| tests/unit/observability/behavior/test_phase23_episode_detector.py | test_behavior_episode_detector.py |
| tests/unit/observability/behavior/test_phase24_behavior_metric_window.py | test_behavior_metric_window.py |
| tests/unit/observability/behavior/test_phase24_behavior_metrics_aggregator.py | test_behavior_metrics_aggregator.py |
| tests/unit/observability/behavior/test_phase25_behavior_insight_generator.py | test_behavior_insight_generator.py |
| tests/unit/observability/behavior/test_phase25_behavior_pattern_detectors.py | test_behavior_pattern_detectors.py |
| tests/unit/observability/behavior/test_phase26_cohort_analyzer.py | test_behavior_cohort_analyzer.py |
| tests/unit/observability/behavior/test_phase26_entity_behavior_scorecard.py | test_entity_behavior_scorecard.py |
| tests/unit/observability/behavior/test_phase26_run_behavior_comparison.py | test_run_behavior_comparison.py |
| tests/unit/observability/behavior/test_phase26_run_behavior_scorecard.py | test_run_behavior_scorecard.py |
| tests/unit/observability/budget/test_phase28_observability_budget_profile.py | test_observability_budget_profile.py |
| tests/unit/observability/budget/test_phase28_sampling_policy.py | test_sampling_policy_fields.py |
| tests/unit/observability/reporting/test_phase27_behavior_artifact_paths.py | test_behavior_artifact_paths.py |
| tests/unit/observability/stream/test_phase21_bounded_observability_queue.py | test_bounded_observability_queue.py |
| tests/unit/observability/test_phase17_causality_chain_reporter.py | test_causality_chain_reporter.py |
| tests/unit/observability/test_phase17_decision_trace_contract.py | test_decision_trace_contract.py |
| tests/unit/observability/test_phase17_decision_trace_validator.py | test_decision_trace_validator.py |
| tests/unit/observability/test_phase8_m46_m47_m48.py | test_story_detector_finding_review_and_baseline_quality.py |
| tests/unit/observability/test_phase9_mining.py | test_simulation_mining_pipeline.py |
| tests/unit/observability/warehouse/test_phase24_behavior_metric_ingestion.py | test_behavior_metric_warehouse_ingestion.py |
| tests/unit/observability/warehouse/test_phase27_behavior_warehouse_schema.py | test_behavior_warehouse_schema.py |

### Batch 3 name table

| old | new |
|---|---|
| tests/unit/domains/combat_engagement/test_phase4_combat_engagement_boundary.py | test_combat_engagement_service_boundary.py |
| tests/unit/domains/combat_engagement/test_phase4_combat_engagement_events.py | test_combat_engagement_decision_trace.py |
| tests/unit/domains/combat_engagement/test_phase4_combat_learning.py | test_combat_opponent_learning.py |
| tests/unit/domains/combat_engagement/test_phase4_combat_postures.py | test_combat_posture_definitions.py |
| tests/unit/domains/combat_engagement/test_phase4_combat_reassessment.py | test_combat_posture_reassessment.py |
| tests/unit/domains/combat_engagement/test_phase4_engagement_risk.py | test_engagement_risk_evaluator.py |
| tests/unit/domains/combat_engagement/test_phase4_posture_selector.py | test_combat_posture_selector.py |
| tests/unit/domains/combat_engagement/test_phase4_posture_to_intent.py | test_combat_posture_to_intent.py |
| tests/unit/domains/combat_engagement/test_phase4_self_combat_estimate.py | test_self_combat_estimate.py |
| tests/unit/domains/cooperation/test_phase7_cooperation_boundary.py | test_cooperation_boundary.py |
| tests/unit/domains/cooperation/test_phase7_cooperation_events.py | test_cooperation_events.py |
| tests/unit/domains/cooperation/test_phase7_cooperation_intent_bridge.py | test_cooperation_intent_bridge.py |
| tests/unit/domains/cooperation/test_phase7_cooperation_learning.py | test_cooperation_trust_learning.py |
| tests/unit/domains/cooperation/test_phase7_cooperation_postures.py | test_cooperation_posture_definitions.py |
| tests/unit/domains/cooperation/test_phase7_help_need_evaluator.py | test_help_need_evaluator.py |
| tests/unit/domains/cooperation/test_phase7_partner_candidate_provider.py | test_partner_candidate_provider.py |
| tests/unit/domains/cooperation/test_phase7_partner_fit_evaluator.py | test_partner_fit_evaluator.py |
| tests/unit/domains/cooperation/test_phase7_party_cohesion_service.py | test_party_cohesion_service.py |
| tests/unit/domains/cooperation/test_phase7_party_objective_alignment.py | test_party_objective_alignment.py |
| tests/unit/domains/information/test_phase5_belief_route_impact.py | test_belief_route_impact.py |
| tests/unit/domains/information/test_phase5_information_assimilation.py | test_information_assimilation_service.py |
| tests/unit/domains/information/test_phase5_information_boundary.py | test_information_query_model.py |
| tests/unit/domains/information/test_phase5_information_events.py | test_information_contradiction_trace.py |
| tests/unit/domains/information/test_phase5_information_query_router.py | test_information_query_router.py |
| tests/unit/domains/information/test_phase5_information_response_normalizer.py | test_information_response_normalizer.py |
| tests/unit/domains/information/test_phase5_information_source_profile.py | test_information_source_profile.py |
| tests/unit/domains/information/test_phase5_observation_belief_bridge.py | test_observation_belief_bridge.py |
| tests/unit/domains/information/test_phase5_source_trust_update.py | test_source_trust_update.py |
