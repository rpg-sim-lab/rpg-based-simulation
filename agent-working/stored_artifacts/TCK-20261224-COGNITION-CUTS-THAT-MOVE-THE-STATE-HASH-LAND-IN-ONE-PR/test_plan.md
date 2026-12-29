---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261224-COGNITION-CUTS-THAT-MOVE-THE-STATE-HASH-LAND-IN-ONE-PR
artifact_type: test_plan
date: 2026-12-29
tags: [cognition, feature-flags]
---

# Test Plan — TCK-20261224-COGNITION-CUTS-THAT-MOVE-THE-STATE-HASH-LAND-IN-ONE-PR

"Step" is the plan step whose commit makes the change.

## 1. Delete (they test only removed code)

| Step | Files or tests |
|---|---|
| 2 | `tests/unit/domains/memory/`, `tests/unit/domains/time/`, `tests/integration/domains/memory/`, `tests/unit/domains/adventure/test_memory_informed_scoring.py`, `tests/integration/scenarios/test_causal_memory_route_scoring_e2e.py`, `tests/integration/scenarios/test_temporal_causal_spatial_memory_scenarios.py`, `tests/unit/entity/test_temporal_and_causal_memory_models.py`, `tests/mechanic_scenarios/test_temporal_pressure_gated_dormancy.py`, `tests/mechanic_scenarios/test_causal_spatial_memory_gated_visit_tracking.py`, `tests/architecture/test_memory_update_phase_pipeline_ordering.py` |
| 3 | `tests/unit/strategic/test_role_model_state.py`; in `test_imitation_service.py` the two scaling tests (:57,:69); in `test_species_intelligence_tier_corpus.py` the two fidelity tests (:34,:40); `tests/integration/scenarios/test_cognition_hierarchy_e2e.py` whole (both tests are about the role model); in `test_cognition_model_schema.py` :60,:69 |
| 5 | `tests/unit/domains/perception/`, `tests/integration/domains/perception/`, `tests/integration/scenarios/test_perception_attention_scenarios.py`, `tests/unit/entity/test_perception_model.py`, `tests/mechanic_scenarios/test_perception_pipeline_wiring.py`; in `tests/unit/domains/fame/test_legend_fact.py` the signal test (:65); in `test_fame_legend_fact_distinctness.py` the phase part (:99-126) |
| 6 | in `test_capacity_enforcement.py` the hypothesis and zone cases; in `test_belief_cycle.py` the hypothesis part (:113-120); in `test_cognition_graph_export.py` the hypothesis nodes; in the source trust and marriage tests only the assertions on the removed field |
| 7 | in `tests/unit/social/test_relationships.py` the debt, fear, salience, betrayal-list and prune cases (:52-60,87-103,177-213); in `test_social_memory_service.py` the place part (keep nemesis); `test_region_lookup_policy.py:204-208` |
| 8 | `tests/unit/domains/emotion/test_habit_*.py`, `tests/integration/domains/emotion/test_habit_bias_pipeline_wiring.py`, `tests/unit/tactical/test_habit_bias_action_style_wiring.py`, `tests/architecture/test_habit_bias_personality_frozen.py`; in `tests/unit/movement/test_tactical_movement.py` the habit cases (:205-260); in `test_emotion_recovery_habit_scenarios.py` the habit test (:17), keep the other two |

Deleted mechanic scenarios also leave `tests/tools/test_mechanic_scenarios_use_the_shared_runner.py:29,55,66`.

## 2. Move to a live path (the rule is live; only the marker was dead)

| Step | Test | New marker |
|---|---|---|
| 2 | `tests/unit/movement/test_movement_spatial_regression.py:230-260` (movement keeps an earlier cognition write) | a `known_places` entry |
| 2 | `tests/integration/scenarios/test_commitment_reputation_scenarios.py:116-160` (quest reward keeps an earlier write) | a `known_places` entry |
| 2 | `test_act_proposal_effects_once_through_the_real_tick.py:150-170` (C2) with `tests/helpers/act_proposal_scenes.py:127-135` | stage nothing by flag. Give the attacker a `known_places` entry and assert it is still there after a tick with combat learning on. If C1 already fails when the bundle is lost, delete C2 and say so in the commit |
| 2 | `test_known_places_writer.py:179-192` (order and no flag) | keep "no flag argument"; order against `actor_validity` and `self_model` |
| 4 | `test_known_places_writer.py:173-176` (`home_base="x"` marker) | a `swept_cells` mark |
| 6 | `test_imitation_service.py:83` (capacity service signature) | move to `test_cognition_capacity.py`, without `reserved_detour_depth` |
| 6 | `tests/unit/core/test_entity_integrity.py:180,196-215,273-295`, `tests/helpers/entities.py:287-303` | leads and concerns |
| 7 | `tests/unit/progression/test_lifecycle.py:1065-1084` | `familiarity_history` |
| 7 | `tests/helpers/entities.py:107-109`, `tests/refactor/test_import_compatibility.py:3`, `tests/unit/social/test_social_lifecycle.py:4` | drop the removed names |
| 8 | `tests/unit/kernel/test_executor_context_parity.py:62` | drop the key, or use another flag that exists |

Others whose text or expectation names a removed thing: `test_phase_dependency_graph.py` (2), `test_near_death_hardening_emotion.py:7,86` and `test_action_routing_combat_loss_world_event.py:3-6` (2, comments), `test_mate_gate.py:56`, `test_marriage.py:112,132`, `test_source_trust.py:48,58`, `test_source_trust_update.py:28,40`, `test_cognition_capacity.py:32` (6), the five observability cognition files (6), `test_mechanism_atlas_regenerate.py:112`, `test_mechanism_state_caller_check.py:74-89,176-178,223-239,282` (each with its registry row, plan rule 9).

Leave alone: fixture strings in `tests/tools/test_open_ticket_overlap*.py`, `tests/tools/fixtures/`, `tests/fixtures/`, `tests/tools/test_replay_digest_kit.py`; `NavigationExperienceMemory`, `claim_failed_search`, `sleep_debt_delta` (other things with similar names).

## 3. Add

| Step | Test | Shows |
|---|---|---|
| 1 | `test_checkpoint_schema.py::test_a_declared_removed_field_loads_and_the_others_keep_their_values` | the values after the removed field do not shift |
| 1 | `::test_a_declared_removed_class_loads_and_its_field_is_dropped` | the stand-in is not left in the state |
| 1 | `::test_an_undeclared_removal_is_still_refused_before_unpickling` | the guard is as strict as before |
| 1 | `::test_a_loaded_body_is_hashed_from_its_fields_not_from_its_saved_dict` | hash first, save, load, change one saved cached dict in between: the digest equals a fresh build |
| 1 | `::test_a_class_with_a_declared_rename_and_a_removed_field_loads` | the renamed field gets the old value under its new name, and the removed one is dropped |
| 1 | `::test_a_removed_field_on_a_record_not_saved_as_a_list_is_refused` | an unslotted dataclass raises `CheckpointSchemaError` and no value shifts silently. A list of the wrong length raises too (`strict=True`) |
| 2 | `test_proof_digest_contract.py`: rename the pin test to v6 with `FIXTURE_DIGEST_V6`; `_v5_form` puts the removed keys back with literal default values and must give `FIXTURE_DIGEST_V5`; build `_v4_form`, `_v3_form` and `_v2_form` on top of `_v5_form` | only the named keys moved. Grows with each step under v6. If Part B is its own pull request, step 6 adds `FIXTURE_DIGEST_V7` and `_v6_form`, and `_v5_form` builds on it |
| 2 | `::test_every_declared_removal_is_really_gone` in `test_checkpoint_schema.py` | no declared field still exists on its class; no declared class still imports |
| 7 | `::test_a_checkpoint_with_a_marriage_and_a_trusted_source_from_before_the_cut_loads` | bodies built with the real old field lists of `MarriageState`, `SourceTrustEntry`, `SocialComponent` and `SpatialMemory` (patch the class to a dataclass with the old list while saving, as `_old_shape_dumps` in `test_checkpoint_group_fields.py` does) |

Break it once by hand for each new test (empty the table, or leave the cache in place) and see it fail. Record that in the ticket.

Scheme names to change in step 2: `test_hash_scheduler.py:117`, `test_canonical_digest_equals_reference.py:308-309`, `test_fight_record.py:272-280`, `test_proof_digest_populated_parity.py:111`, `test_benchmark_record.py:96` (its bad example is "v6": use "v99", so a later version does not touch it) and :103-107. The same places change again in step 6 if the scheme becomes v7.

## 4. Pins, allowlists and baselines that move

Named only. Rows go with their subject; a request for a new or higher row is a STOP.

- `tests/architecture/state_digest_allowlist.yaml`: rows under `cognition.memory.{causal,experience,social}`, `memory.spatial.{dangerous_routes,failed_search_locations,known_resource_sites,safe_routes,visited_regions}`, `relationships.{known_partners,private_trust}`, `subjective.{perception,time}` (:112-142, :187-233, :253-269, :284-374) and `strategic.profile.{max_candidate_zones,max_hypotheses,reserved_detour_depth}` (:485,:500,:515), plus any "unexercised" row of a removed field.
- `tests/architecture/tuning_literal_allowlist.yaml:161-164,321-324`, `tuning_literal_baseline.yaml:331-334` and the memory and perception rows.
- `tests/unit/engine/test_decisions_read_bodies_through_perception.py:28,60`.
- `codebase/structure/importlinter.toml:172-173`, `import_layers_baseline.txt:116-117`.
- `codebase/baselines/`: `mypy_baseline.txt:275-276,966-984`; `pyrefly_baseline.json` from :824; `code_health_exceptions.jsonl:826-830,900-909,918-933,968-970,2923-2929`, and rows of edited files whose number falls.
- `tests/unit/kernel/golden/live_signals_v1.json` (steps 2, 3, 8); `docs/performance/phase_inventory.{json,md}` (steps 2, 3, 8).
- `FIXTURE_DIGEST_V6` (steps 2 to 8; in two parts, steps 2 to 5, then `FIXTURE_DIGEST_V7` in steps 6 to 8).
- `registries/mechanisms.yaml` rows and the three card and node mappings: plan, rule 9.
- `tests/unit/tools/test_mechanism_atlas_regenerate.py:112,132-133`: `role_model_imitation` leaves the unmapped set (step 3; the text says 45), and the 73 mapped ids fall by two in step 2 and by one each in steps 4, 5 and 7, to 68. `test_mechanism_wiring_map_classdef.py:59,65`: the `MEM` example moves to another mapped node (step 2); check the other examples when `PER` goes (step 5).
- The trust ticket's guard list: the `prune_low_salience` entry (step 7).
- Not touched: `FIELD_RULES` and its pinned set; `tests/perf/baselines/`; `tests/mutation/baselines/`.

## 5. Final check (on the last head of each pull request; needs a host slot)

Folders: `tests/unit/{engine,core,entity,strategic,social,domains,tactical,movement,kernel,progression,perf,tools,observability,actions,world}`, `tests/integration/{domains,scenarios,observability}`, `tests/mechanic_scenarios`, `tests/architecture`, `tests/refactor`, `tests/tools`, `tests/simulation_quality`, `tests/certification`, with the slow tests of these folders.

Per commit, a worker runs only the tests named in the step's rows, `test_checkpoint_schema.py`, `test_checkpoint_group_fields.py`, `test_proof_digest_contract.py`, `test_canonical_digest_equals_reference.py`, `test_state_digest_covers_every_field.py`, `test_live_signal_golden.py`.

Gates: code health; `lint-imports --no-cache --config codebase/structure/importlinter.toml`; `python3 tools/perf/phase_inventory.py --check docs/performance/phase_inventory.json`; mypy.

mypy files:
- `src/engine/`: checkpoint, checkpoint_schema, scenario_checkpoint, pipeline, phase_graph, patches, movement, tactical, known_places, decision/decide, domain/core_actions, pipeline_phases/capacity_enforcement, access_audit/report, access_audit/declarations
- `src/core/`: cognition, strategic, canonical_strata, state, builder, models/social, update_models/social, update_models/strategic
- `src/domains/`: optimization/feature_flags, adventure/scoring, adventure/schema, fame/legend, information/trust, emotion/`__init__`
- `src/strategy/cognition_capacity`; `src/systems/strategic_systems/`: belief, detour, cognition_export; `src/systems/social_systems/`: appraisal, relationships, memory
- `src/perf/benchmark_record`; `src/observability/cognition/`: schema, diff_builder, feature_extractor; `src/observability/reporting/run_report`
- `tools/rpg_measure/goal_baseline_common`

Name search (first criterion), over src, tools, tests, data, config, frontend/src and registries:

```
grep -rnwE "ENABLE_MEMORY_UPDATE|ENABLE_HABIT_BIAS_ACTION_STYLE|ENABLE_ROLE_MODEL_IMITATION|MemoryUpdatePhase|HabitBias[A-Za-z]*|HabitMemory|RoleModel[A-Za-z]*|role_model|PerceptionModel|PerceptionUpdatePhase|PerceptionFilterService|Perceived(Entity|Resource|Service|Threat|Opportunity)|IgnoredSignal|AmbitionProfile|MoralPreferenceProfile|RiskModel|TemporalModel|TemporalPressureService|DeadlineEntry|CooldownEntry|StalenessEntry|DelayRiskEntry|ExperienceMemory|CausalMemory(Entry)?|RegionVisitMemory|RouteMemory|ResourceSiteMemory|FailedSearchMemory|SocialMemory|TrustEntry|PartnerMemory|home_base|visited_regions|memory_adjustment|live_action_style|HypothesisState|CandidateZone|hypotheses|candidate_zones|max_hypotheses|max_candidate_zones|reserved_detour_depth|married_tick|last_outcome|debt_history|fear_history|salience_history|place_attachment|betrayal_records|BetrayalRecord|prune_low_salience|tick_place_attachment|to_world_signal|temporal_pressure|causal_spatial_memory|role_model_imitation|declared_cognition_schema|commitment_betrayal" src tools tests data config frontend/src registries
```

Expected hits: the two removal tables, the checkpoint and digest tests of section 3, old fixtures named in section 2, "hypotheses" in `src/observability/understanding/` with its tests, and the history notes in `mechanism_state_caller_check.py:7-31,263`. The id `perception` is too common a word for this search: check that `registries/mechanisms.yaml`, the three mapping files and `docs/engine/capability_registry.yaml` no longer hold it as an id or a `depends_on`. If Part A lands alone, search only for the names of steps 2 to 5.
