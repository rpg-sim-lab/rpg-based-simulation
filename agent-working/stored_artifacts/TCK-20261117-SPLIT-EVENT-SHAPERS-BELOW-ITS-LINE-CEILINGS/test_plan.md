---
status: active
layer: observability
authority: P2
audience: agent
artifact_type: test_plan
ticket_id: TCK-20261117-SPLIT-EVENT-SHAPERS-BELOW-ITS-LINE-CEILINGS
phase: open
date: 2026-12-25
tags: []
---

# Test plan

## Pinned tests (assertions unchanged)
- `tests/unit/observability/`: all `test_event_shapers*.py`, `test_event_emit_order.py`, `test_cognition_update_events.py`, `test_attack_rows_read_the_hit_itself.py`, `test_entity_kind_constants.py`, `test_meals_births_and_deaths_as_events.py` (patch strings retargeted), `test_event_extractor_characterization.py` (extractor side only; it does not call the shapers).
- `tests/unit/engine/test_fight_record.py`, `tests/unit/engine/test_kind_experience.py`, `tests/unit/progression/`.
- `tests/unit/core/test_occupation_label_readers.py` (path lists retargeted).
- `tests/mechanic_scenarios/test_the_event_stream_shows_a_hit_that_a_heal_or_the_land_shares_its_tick_with.py`, `tests/integration/domains/adventure/test_harvest_to_event.py`, `tests/integration/scenarios/test_information_belief_scenarios.py`, `tests/simulation_quality/test_faction_tension_crossing.py`, `tests/simulation_quality/test_region_transformation_pipeline_corpus.py`.
- `tests/architecture/` (phase18 file set retargeted), `tests/tools/test_perf_inventories_committed_in_sync.py`, `tests/unit/tools`.

## Static checks
- A fresh-interpreter import of each new module and of `event_shapers` (the import order changes, so this shows a cycle).
- `lint-imports`, code-health `check`, mypy gate, pyrefly report. An undefined name in a moved module must show here (ruff F821), because the kernel swallows shaper exceptions.
- AST proof for commit 2 (as the intelligence split's `astproof.py`): every class and helper equal by name and body to the base; only import statements differ.

## Before/after event stream
Script, kept in this artifact folder: wrap `event_shapers.run_shadow_shapers`, call through, and write one canonical line per returned event per tick (the `canonical` form in `tests/unit/observability/extractor_characterization/recorder_plugin.py`, without `timestamp`, `created_at`, `event_id`). Build the kernel with `tools.test_architecture.rpg_gate_run.build_kernel`, audit mode, `PYTHONHASHSEED=0`, no flag overrides. Run at the merge base and at head; `cmp` the two files.

- Proposed: `urban_political`, seed 42, 2000 ticks. Extend or change the world if a shaper is silent. World and length are to be agreed with rpg-planner-ubuntu. Not yet run, so which types appear is unknown.
- Fail the proof if either log contains "push_event_shapers raised".
- Fail it if any of the ten shapers has no event in the stream.
- Report a count per type and name every type that the run did not emit: it is covered by its unit test only.

## Types to report, by shaper

| Shaper | Event types |
|---|---|
| Combat | `combat_engagement_ended`, `combat_resolved`, `entity_killed`, `hero_death_unrecorded`, `hazard_drain_applied`, `combat_initiated`, `combat_damage`, `near_death_survival` and the other `hit_events` types |
| Economy | `resource_harvested`, `item_crafted`, `shop_transaction`, `trade_executed`, `quest_reward_dispensed`, `gold_sink_fired`, `paid_information_transaction`, `paid_info_transaction`, `paid_info_changed_goal` |
| Faction | `diplomatic_transition`, `alliance_proposed`, `alliance_accepted`, `territory_ownership_changed`, `resource_seized`, `faction_tension_delta`, `war_declared`, `military_conflict_resolved`, `faction_trajectory_stagnant` |
| Strategy | `route_selected`, `action_executed`, `route_family_first_use`, `defer_with_reason`, `blocker_removed`, `self_model_updated`, `belief_assimilated`, `belief_updated`, `route_new_query`, `cooperation_event`, `lead_certainty_changed`, `lead_certainty_updated`, `belief_stale`, `decision_diverged_by_belief`, `decision_divergence_detected` |
| Progression | `xp_granted`, `level_up`, `skill_unlocked`, `trait_expressed`, `pillar_trait_unlocked`, `progression_conversion_applied`, `entity_evolved` (no writer of `kind_set` in `src/`: unit test only), `progression_plateau_detected` |
| World dynamics | `demographic_mortality`, `demographic_birth`, `boss_spawned`, `narrative_milestone`, `raid_party_spawned`, `ecology_cycle_completed`, `spawn_cadence_fired`, `region_trauma_delta`, `threat_evolved`, `region_ownership_changed`, `region_transformed`, `building_sabotaged`, `calamity_spawned`, `world_emergence_event` |
| Deferred instrumentation | `resource_node_depleted`, `resource_node_regenerated`, `node_recharged`, `faction_extinct` |
| Social | `group_joined`, `group_expelled`, `reputation_delta`, `social_memory_created`, `contract_offer_created`, `contract_offer_accepted`, `contract_completed`, `contract_lapsed`, `contract_expired_offer`, `contract_milestone_completed` |
| Narrative | `quest_event` |
| Agency | `commitment_abandoned`, `rejection_cascade_tick` |
| `run_shadow_shapers` | `conservation_law_verified` |

A name search found a test mentioning each type; it was not checked that each test asserts the emission. Check that for every type the run does not emit.
