---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261221-CLOSED-PLANS-HISTORICAL-WITH-LANDED-LINE
artifact_type: investigation
tags: [process-improvement]
---

# Closed-plan candidates, by folder

Written at close. The signal (an active plan whose cited tickets are all done) is only a lead: it also flags live trackers, references and plans with open items, so each plan needs its owning planner's reading. `status: idea` docs are left out. Marked in R16 (not listed below): docs/plans/idea_semantic_entity_index.md (rpg-designer), 3 agent_infrastructure plans (agent-working-planner-u24), test_architecture/reference/architecture_design_notes.md (testing-planner), and docs/compliance/checklist.md (owner decision 3). `codebase_health/handoffs/**` are session records, not plans, and are left out. Each line ends with its ruling so nobody asks again. Nothing is marked until the owner's OK is recorded; agent_infrastructure was ruled on 2026-12-21 (3 marked, 8 stay active, see the ticket's Implementation Notes).

## docs/plans (top level)
- `docs/plans/audit_fix_plan.md`: cites done tickets: TCK-20260618-AUDIT-EPIC, TCK-20260619-E53-FACTION-DIPLOMACY, TCK-20260627-P0A-ADVENTURE-FLAG, TCK-20260627-P0B-URBAN-RESOURCE-NODES, TCK-20260627-P0C-ENTITY-REGION-ASSIGN, TCK-20260627-P1B-QUEST-ACTIVATION .... Landing evidence not yet read; unmarked until it is. Ruling: owner pending; owner of the call: lead.
- `docs/plans/engine_future_epics_roadmap.md` Ruling: owner pending; owner of the call: lead.
- `docs/plans/idea_frontend_canvas_render_tiers.md` Ruling: NONE, still live (rpg-designer: a reference, or an idea still open).
- `docs/plans/kernel_concurrency_design_review_proposal.md` Ruling: owner pending; owner of the call: lead.
- `docs/plans/long_term_development_roadmap.md` Ruling: owner pending; owner of the call: lead.
- `docs/plans/mechanism_registry_initiative.md` Ruling: NOT historical, live (rpg-planner).
- `docs/plans/mechanism_tier_model_initiative.md` Ruling: NOT historical, live (rpg-planner).
- `docs/plans/status_axis_model.md` Ruling: NONE, still live (rpg-designer: a reference, or an idea still open).
- `docs/plans/world_generation_organic_terrain_epic.md` Ruling: owner pending; owner of the call: rpg-planner (by domain).
- `docs/plans/world_rendering_core_epic.md` Ruling: owner pending; owner of the call: rpg-planner (by domain).

## docs/plans/agent_infrastructure
- `docs/plans/agent_infrastructure/ai_first_hardening_epics/model_routing_mechanical_agents_experiment.md` Ruling: NOT historical (agent-working-planner-u24).
- `docs/plans/agent_infrastructure/ai_first_hardening_epics/task_success_rate_metric_experiment.md` Ruling: NOT historical (agent-working-planner-u24).
- `docs/plans/agent_infrastructure/ai_first_hardening_epics/ticket_claim_detection_experiment.md` Ruling: NOT historical (agent-working-planner-u24).
- `docs/plans/agent_infrastructure/ai_first_hardening_epics/workflow_reliability_epic.md` Ruling: NOT historical (agent-working-planner-u24).
- `docs/plans/agent_infrastructure/llm_security_mapping.md` Ruling: NOT historical (agent-working-planner-u24).
- `docs/plans/agent_infrastructure/per_stage_delivery_routes.md` Ruling: NOT historical (agent-working-planner-u24).
- `docs/plans/agent_infrastructure/plans_tracking.md` Ruling: NOT historical (agent-working-planner-u24).

## docs/plans/architecture
- `docs/plans/architecture/engine_execution_modes_proposal.md`: cites done tickets: TCK-20261006-COMBAT-ENGAGEMENT-HOSTILITY-PROJECTION-COST-STEP, TCK-20261023-ARCHITECTURE-ENGINE-MODES-PROPOSAL-UPDATE, TCK-20261129-REPLAY-STATE-HASH-FOLLOWS-A-DECLARED-CADENCE. Landing evidence not yet read; unmarked until it is. Ruling: owner pending; owner of the call: lead.
- `docs/plans/architecture/faster_feature_testing_draft_tickets.md`: cites done tickets: TCK-20261006-COMBAT-ENGAGEMENT-HOSTILITY-PROJECTION-COST-STEP, TCK-20261006-COOPERATION-PENDING-OFFER-SCAN-IS-QUADRATIC-PER-TICK, TCK-20261016-EVENT-FILE-KEEPS-EVERY-EVENT-THAT-PASSED-THE-MODE-FILTER. Landing evidence not yet read; unmarked until it is. Ruling: owner pending; owner of the call: lead.

## docs/plans/aseprite-mcp-pixel-art
- `docs/plans/aseprite-mcp-pixel-art/README.md` Ruling: owner pending; owner of the call: asset-planner (offline, on hold).

## docs/plans/codebase_health
- `docs/plans/codebase_health/codebase_domain_root.md`: cites done tickets: TCK-20261004-CODEBASE-HEALTH-HISTORY-MOVE. Landing evidence not yet read; unmarked until it is. Ruling: owner pending; owner of the call: lead.
- `docs/plans/codebase_health/import_linter_adoption_ticket_brief.md`: cites done tickets: TCK-20261004-IMPORT-LINTER-ADOPTION. Landing evidence not yet read; unmarked until it is. Ruling: owner pending; owner of the call: lead.
- `docs/plans/codebase_health/import_linter_evaluation.md`: cites done tickets: TCK-20261004-IMPORT-LINTER-ADOPTION, TCK-20261004-IMPORT-LINTER-EVALUATION, TCK-20261005-IMPORT-LINTER-FLIP-AND-TEST-RETIREMENT. Landing evidence not yet read; unmarked until it is. Ruling: owner pending; owner of the call: lead.
- `docs/plans/codebase_health/import_linter_flip_batch_brief.md`: cites done tickets: TCK-20261003-PARITY-LEDGER-REMEDIATION-EPIC, TCK-20261004-IMPORT-LINTER-ADOPTION, TCK-20261005-IMPORT-LINTER-FLIP-AND-TEST-RETIREMENT, TCK-20261012-MYPY-DEV-PIN. Landing evidence not yet read; unmarked until it is. Ruling: owner pending; owner of the call: lead.
- `docs/plans/codebase_health/knowledge_lock_transit_test_brief.md`: cites done tickets: TCK-20261011-HANDOVER-TRANSIT-TEST-HOME-ISOLATION, TCK-20261011-KNOWLEDGE-TORCH-CPU-INDEX-IN-LOCK. Landing evidence not yet read; unmarked until it is. Ruling: owner pending; owner of the call: lead.
- `docs/plans/codebase_health/python_code_craft_foundation_ticket_brief.md`: cites done tickets: TCK-20260702-CI-REQUIREMENTS-SPLIT, TCK-20260930-SAME-NAME-DIVERGENT-CLASS-PAIRS. Landing evidence not yet read; unmarked until it is. Ruling: owner pending; owner of the call: lead.
- `docs/plans/codebase_health/python_code_craft_gates_flip_ticket_brief.md`: cites done tickets: TCK-20261003-CODE-HEALTH-GATES-FLIP-BLOCKING, TCK-20261003-PYTHON-CODE-CRAFT-GATES-EPIC, TCK-20261004-AST-GREP-RULE-PACK-FLIP-BLOCKING, TCK-20261004-AST-GREP-SARIF-AND-SNAPSHOT, TCK-20261004-CODE-HEALTH-IMPACT-TESTS-LOCAL-ENV, TCK-20261004-CODEBASE-HEALTH-HISTORY-MOVE .... Landing evidence not yet read; unmarked until it is. Ruling: owner pending; owner of the call: lead.
- `docs/plans/codebase_health/python_code_craft_m4_gates_ticket_brief.md`: cites done tickets: TCK-20261002-PYTHON-CODE-CRAFT-EPIC. Landing evidence not yet read; unmarked until it is. Ruling: owner pending; owner of the call: lead.
- `docs/plans/codebase_health/python_code_craft_m5_structure_ticket_brief.md`: cites done tickets: TCK-20261003-CODE-HEALTH-GATES-FLIP-BLOCKING. Landing evidence not yet read; unmarked until it is. Ruling: owner pending; owner of the call: lead.
- `docs/plans/codebase_health/python_code_craft_m6_agent_integration_ticket_brief.md`: cites done tickets: TCK-20261004-PYTHON-CODE-CRAFT-AGENT-INTEGRATION-EPIC. Landing evidence not yet read; unmarked until it is. Ruling: owner pending; owner of the call: lead.
- `docs/plans/codebase_health/python_code_craft_type_checker_trial.md`: cites done tickets: TCK-20261003-TYPE-CHECKER-TRIAL, TCK-20261021-PYREFLY-ADVISORY-REPORT. Landing evidence not yet read; unmarked until it is. Ruling: owner pending; owner of the call: lead.
- `docs/plans/codebase_health/repo_root_layout_ticket_brief.md`: cites done tickets: TCK-20261008-BACKEND-IMAGE-BUILDS-FROM-UV-LOCK, TCK-20261008-DROP-MAKE-BAT, TCK-20261008-DROP-UNUSED-REQUIREMENTS-EXPORT, TCK-20261008-GRAPH-HTML-JS-DEPS-BESIDE-TOOL, TCK-20261008-NOJEKYLL-TO-DOCS-SITE-STATIC, TCK-20261008-OPS-FILES-INTO-DOCKER-DIR .... Landing evidence not yet read; unmarked until it is. Ruling: owner pending; owner of the call: lead.
- `docs/plans/codebase_health/ubuntu_26_runner_precheck.md`: cites done tickets: TCK-20261009-UBUNTU-26-RUNNER-PRECHECK. Landing evidence not yet read; unmarked until it is. Ruling: owner pending; owner of the call: lead.

## docs/plans/design_enhancement
- `docs/plans/design_enhancement/performance_optimization/performance_m1_correctness_prerequisites_epic.md` Ruling: owner pending; owner of the call: rpg-planner (by domain).
- `docs/plans/design_enhancement/performance_optimization/performance_m3_phase_observability_foundation_epic.md` Ruling: owner pending; owner of the call: rpg-planner (by domain).
- `docs/plans/design_enhancement/performance_optimization/performance_m5_exact_optimization_delivery_epic.md` Ruling: owner pending; owner of the call: rpg-planner (by domain).

## docs/plans/rpg_design_roadmap
- `docs/plans/rpg_design_roadmap/rpg_culture_drift_hardening_plan.md` Ruling: DEFERRED until the M1 PRs land (rpg-planner).
- `docs/plans/rpg_design_roadmap/rpg_idea66_region_place_rebuild_plan.md` Ruling: DEFERRED until the M1 PRs land (rpg-planner).
- `docs/plans/rpg_design_roadmap/rpg_knowledge_investigation_closure_plan.md` Ruling: DEFERRED until the M1 PRs land (rpg-planner).
- `docs/plans/rpg_design_roadmap/rpg_m5_memory_reputation_epic.md` Ruling: DEFERRED until the M1 PRs land (rpg-planner).
- `docs/plans/rpg_design_roadmap/rpg_m6_political_identity_epic.md` Ruling: DEFERRED until the M1 PRs land (rpg-planner).
- `docs/plans/rpg_design_roadmap/rpg_m7_simq_pillar_integration_epic.md` Ruling: DEFERRED until the M1 PRs land (rpg-planner).
- `docs/plans/rpg_design_roadmap/rpg_social_narrative_mechanics_hardening_plan.md` Ruling: DEFERRED until the M1 PRs land (rpg-planner).

## docs/plans/simulation_semantic_control_plane
- `docs/plans/simulation_semantic_control_plane/README.md` Ruling: NOT historical, live (rpg-planner).
- `docs/plans/simulation_semantic_control_plane/architecture.md` Ruling: NOT historical, live (rpg-planner).
- `docs/plans/simulation_semantic_control_plane/finding_triage_log.md` Ruling: NOT historical, live (rpg-planner).
- `docs/plans/simulation_semantic_control_plane/roadmap.md` Ruling: NOT historical, live (rpg-planner).
- `docs/plans/simulation_semantic_control_plane/rollout_plan.md` Ruling: NOT historical, live (rpg-planner).

## docs/plans/systemic_world
- `docs/plans/systemic_world/experience_memory_design.md` Ruling: NOT historical, live (rpg-planner).

## docs/plans/test_architecture
- `docs/plans/test_architecture/reference/baseline_change_policy.md` Ruling: NOT historical, live reference (testing-planner).
- `docs/plans/test_architecture/reference/current_test_system_overview.md` Ruling: NOT historical, live reference (testing-planner).
- `docs/plans/test_architecture/reference/rpg_gate_baseline_format.md` Ruling: NOT historical, live reference (testing-planner).
- `docs/plans/test_architecture/reference/run_ledger.md` Ruling: NOT historical, live reference (testing-planner).

## docs/plans/visual-asset-foundation
- `docs/plans/visual-asset-foundation/README.md` Ruling: owner pending; owner of the call: asset-planner (offline, on hold).

## docs/plans/visual-asset-management-runtime-integration
- `docs/plans/visual-asset-management-runtime-integration/README.md` Ruling: owner pending; owner of the call: asset-planner (offline, on hold).
