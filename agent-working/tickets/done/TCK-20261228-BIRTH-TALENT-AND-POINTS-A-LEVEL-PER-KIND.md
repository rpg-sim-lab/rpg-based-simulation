---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261228-BIRTH-TALENT-AND-POINTS-A-LEVEL-PER-KIND
phase: done
date: 2026-12-28
tags: []
---

# TCK-20261228-BIRTH-TALENT-AND-POINTS-A-LEVEL-PER-KIND

## Title
A body is born with a talent, and takes after a parent

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R3

## Estimate
files 24; src 150-300; layers 4; one pull request, three worker runs

## Request Summary
Part 5a of the milestone page "Creatures grow and fight in their own way", approved by the owner on 2026-12-28 (#1093 8142743587). Design v6, T1 (#1093 8138986648, 8138898721).

## Scope
1. Five ranks as rows: common 600, promising 250, gifted 110, excellent 35, legendary 5 of 1,000; 0, 1, 2, 3, 5 extra points a level.
2. (Points a level per kind: moved to TCK-20261229-EACH-KIND-GROWS-AT-ITS-OWN-PACE, which goes first.)
3. A child takes after one parent, the better one in 7 of 10; half the time that rank, else one lower; the better of that and its own roll. Legendary is only ever rolled: such a parent hands on excellent.
4. The potential score is calculated for the page and the report; nothing stores it and no creature reads it.
5. The birth names the rank.

## Out of Scope
Birth traits (5b); what elders see in a child.

## Acceptance Criteria
- For results by kind in the daily report, the rank stands on the body row of the review record; an event name alone gives only one total (testing-planner, 2026-12-28).
- Two parents and three children: the ranks follow the family rule; same seed, same ranks.
- A higher rank of the same kind and level has placed more points.
- No decision reads the rank or the potential score.
- Real kernel, default flags, two kinds or more, a final result and a control.
- Its first values stand in data, conditions included; a row picks conditions the code knows by name and holds no formula (#1093 8142474941).
- Its content covers every kind in the daily worlds, or one line says why a kind has none.
- The PR body has the Watch / Wrong if line and the SimQ coverage line; the daily batch after it is read.

## Related Tickets
- TCK-20261227-A-BODY-CHOOSES-WHERE-ITS-LEVEL-UP-POINTS-GO (done before)
- TCK-20261229-EACH-KIND-GROWS-AT-ITS-OWN-PACE (goes first)
- TCK-20261207-COGNITION-C1-BODIES-OF-ONE-KIND-VARY-IN-ATTRIBUTES-APTITUDES-TRAITS-AND-PHYSIQUE (5a and 5b replace its attribute, aptitude and inheritance scope)
- TCK-20261207-CONTENT-IS-ENRICHED-WITH-VARIATION-WITHIN-A-KIND-AND-POPULATED-VALUES

## Related Docs
docs/plans/systemic_world/character_building_design.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261228-BIRTH-TALENT-AND-POINTS-A-LEVEL-PER-KIND/

## Related Code Areas
src/core/birth_gift.py (new); src/content_semantics/birth_talent.py (new); the makers of bodies; src/world/births.py; src/engine/level_up_choice.py; src/engine/checkpoint_fields.py; the campaign survivor record; the review record and its page

## Assumptions / Open Questions
None now.

## Durable state, lifecycle and clocks
The birth gift record: its six never-read multipliers go, the rank takes their place. Written once at birth. An old checkpoint loads as common.

## Problem
Every body of a kind has the same future. The birth gift record that exists holds six numbers nobody reads.

## Approach
The roll has its own seeded sub-id from the world's seed and the body's number.

## Revert Path
Revert the PR; its rows and its code go together.

## Implementation Notes
**Run 1** (plan step 2, the rule alone). `BirthGift(rank)`, the `birth_talent` settings block (`progressionsettings.v6`) with its load refusals, and `src/progression/birth_talent.py`; nothing calls the module yet. Draws: `Domain.PROGRESSION`, tick 0, the body's number, sub ids 4096 (own roll), 4352 (which parent), 4608 (keeps the rank), an `IntEnum` because they are identifiers. `potential` takes the kind's points and the general points as numbers: the registry layer contract forbids `progression -> engine`.

**Run 2** (steps 3 and 4 without the clean-up). `LifecycleComponent.birth_gift` and `PregnancyState.father_gift` take the two profile fields' places, with `FieldRule` rows (`replaces`; an old profile becomes None). Restore refuses a saved rank with no row (`check_birth_gifts`, `UnknownBirthRankError`). `with_birth_gift(body, gift)` is the one setter. `NewbornBirth` carries one `gift`, which `_birth_at_term` works out with `child_gift` for the child's number. `_fallback_genetics`, `_combined_genetics`, `LifecycleUpdate.genetic_profile_set` and the two `birth_record` profile parameters are gone. Three allowed import edges removed from the layers baseline.
- Still using `GeneticsSystem`: only its own module, the `src/systems/genetics.py` shim and their tests (run 3 removes them). The mechanism row `genetics_aptitude` still names it (run 5).
- Left to run 3: `test_reproduction_cohort_seeding_corpus.py` still reads `genetic_profile` (extra slow, so no kit shows it).
- The births test sets the three draws per child itself (a stand-in generator in the rule module), because a draw cannot be worked out by hand from the hash.
- As with the `refused_tick` rename, a canonical dict cached inside an old pickle keeps the old key until that body is replaced.

**Run 3** (the family scene and the clean-up). `test_a_child_takes_after_a_parent.py`: two litters of three through the kernel's births check, the ranks worked out by hand, with a control without gifts on the parents. `GeneticsSystem` and the tests of its functions are gone; `GeneticProfile` stays for old saves, the skill scaling stays. The `genetics_aptitude` row names `child_gift` and `own_gift`. The cohort corpus test asserts the child's rank and keeps its old name, which `tools/test_architecture/slow_known_reds.yaml` matches (not run here: extra slow).
- Still naming the old system: docs (chapter 01, the lifecycle systems contract), `docs/parity_ledger` entries not checked, a docstring in `test_mechanism_state_caller_check.py` (history) and one in `test_calamity_magical_demonic_reproduction.py`.
- The code health check passes (0 new); it lists rows as gone or improved, and the baseline file was not edited.

**Run 4** (step 5, stopped with a question). Every maker of ruling 7 now ends in `with_birth_gift`, and `EntityCarryForward.birth_rank` carries a survivor's rank. The builder stopped on the layer contract: the world compiler and the spawner may not import `src/progression`. The planner moved the rule and its test to `content_semantics`, beside the personality rule that had the same need, and `UnknownBirthRankError` to `src/core/birth_gift.py`.

**Run 5** (steps 6 and 7 without the page, stopped with a question). `choose_level_up_growth` adds `extra_points` of the body's gift to the points it places; scene `test_a_gifted_body_grows_faster_than_its_brother.py`, written before the effect but not run (the light check does not run mechanic scenarios), so it was not seen red. The birth event names the rank (`talent`). The body row carries `talent` and `potential`. The import contract refused observability reading `level_points` from the engine, so the planner moved that function to `src/content_semantics/level_points.py`; `potential` now takes the species. A guard test lists who may read a rank. The mechanism row `genetics_aptitude` is `done`.

**Run 6** (the review page and the documents). The page keeps the body row's `talent` and `potential` beside `kinds` and shows "birth talent <rank>, potential <score>" for the chosen body. The line is left out for an old file, and also for a body whose `talent` is null. Documents: chapter 01 ("Birth talent" replaces the inheritance section), chapter 05, the progression and lifecycle contracts, entities, the review record's rows, divergence 2.333.
- Not checked: the frontend tests (two added, never run) and the type check, because this worktree has no `frontend/node_modules`.
- Left in documents: the lifecycle contract's skill-scaling part and its source list still name the genetics file (the skill formulas are there); the Aptitudes section of the entities document describes a `+2` level-up on all nine attributes, which is older than this change; the parity ledger was not touched.
- testing-planner still has to be told the two row keys, `talent` and `potential`.

## Test Summary
New scenes (real kernel, default flags): test_a_child_takes_after_a_parent (human and wolf litters, control without gifts on the parents), test_a_gifted_body_grows_faster_than_its_brother. New units: test_birth_talent, test_birth_rank_readers, test_checkpoint_birth_gift, test_every_created_body_has_a_birth_gift, test_carry_forward_birth_gift.

The full check ran on the branch joined with TCK-20261227-SKILLS-BY-NATURE-AND-NEED, in three queued parts:
- all mechanic scenes: 1092 passed, 1 failed (the known defeat test of main, a time limit);
- integration, simulation quality and refactor: 1639 passed, 2 failed. One is the known bravery test of main. The other was a campaign test whose stand-in hero has no real birth gift; the stand-in was given none, and q1431 passes with it;
- unit tests, architecture and static: 11773 passed.

Two new tests of the review page were not run on this host (no frontend packages); CI runs them.

## Files Changed
- codebase/structure/import_layers_baseline.txt
- codebase/structure/importlinter.toml
- data/content/progression/progression_settings.yaml
- data/content/progression/skills.yaml
- docs/architecture/performance_optimization_decisions.md
- docs/brainstorm/rpg_feature_atlas.html
- docs/brainstorm/simulation_capabilities.html
- docs/compliance/checklist.md
- docs/core/attributes_and_classes.md
- docs/core/entities.md
- docs/engine/contracts/rpg_refinement_pillars.md
- docs/engine/contracts/substrate_baseline_contract.md
- docs/engine/deterministic_execution.md
- docs/engine/known_limitations.md
- docs/event_ledger/entity.yaml
- docs/guidelines/intentional_divergences.md
- docs/mechanics/01_entity_anatomy.md
- docs/mechanics/05_world_evolution.md
- docs/mechanics/attribute_progression_contract.md
- docs/mechanics/content_usage_matrix.md
- docs/observability/review_record.md
- docs/parity_ledger/progression.yaml
- docs/parity_ledger/social_narrative.yaml
- docs/parity_ledger/world_dynamics.yaml
- docs/performance/baseline_invalidation_ledger.md
- docs/performance/benchmark_identity_schema.md
- docs/plans/systemic_world/character_building_design.md
- docs/simulation/domains/progression_contract.md
- docs/simulation/lifecycle_systems_contract.md
- docs/simulation_quality/event_type_coverage.md
- docs/world_rules/capability-progression/capability-progression.md
- frontend/src/lib/reviewRecord/record.ts
- frontend/src/review/ReviewApp.tsx
- frontend/src/test/ReviewApp.test.tsx
- registries/mechanisms.yaml
- src/content/matrix_settings.py
- src/content/progression_settings.py
- src/content/repository.py
- src/content/requirements.py
- src/content/settings_schema.py
- src/content/skill_checks.py
- src/content/skills.py
- src/content_semantics/birth_talent.py
- src/content_semantics/level_points.py
- src/core/birth_gift.py
- src/core/builder.py
- src/core/pregnancy.py
- src/core/state.py
- src/core/update_models/body.py
- src/core/updates.py
- src/domains/campaigns/orchestrator.py
- src/domains/campaigns/runner.py
- src/domains/campaigns/state.py
- src/domains/campaigns/survivor_rebuild.py
- src/engine/checkpoint.py
- src/engine/checkpoint_fields.py
- src/engine/evolution.py
- src/engine/legality.py
- src/engine/level_up_choice.py
- src/engine/patches.py
- src/engine/scenario_checkpoint.py
- src/entities/archetype_factory.py
- src/observability/lifecycle_payloads.py
- src/observability/review_record_rows.py
- src/observability/shapers/progression.py
- src/perf/benchmark_record.py
- src/progression/leveling.py
- src/systems/genetics.py
- src/systems/lifecycle_systems/genetics.py
- src/systems/world_systems/generator.py
- src/world/births.py
- src/worldassembly/entity_spawner.py
- src/worldbuilding/compiler.py
- tests/architecture/name_switch_allowlist.yaml
- tests/architecture/state_digest_probe.py
- tests/architecture/tuning_literal_allowlist.yaml
- tests/fixtures/event_extractor_characterization/unit_corpus.jsonl
- tests/integration/campaigns/test_progression_planner_three_episode.py
- tests/integration/observability/test_the_review_record_through_the_real_kernel.py
- tests/integration/optimization/test_component_patch_apply_parity.py
- tests/integration/world/test_newborn_role_through_the_real_compile.py
- tests/mechanic_scenarios/test_a_child_takes_after_a_parent.py
- tests/mechanic_scenarios/test_a_gifted_body_grows_faster_than_its_brother.py
- tests/mechanic_scenarios/test_a_newborn_answers_for_its_own.py
- tests/mechanic_scenarios/test_a_territorial_body_moves_its_home.py
- tests/mechanic_scenarios/test_any_body_that_meets_a_skill_learns_it.py
- tests/mechanic_scenarios/test_entity_role_level_up_branch_value_differential.py
- tests/refactor/test_public_facades.py
- tests/simulation_quality/test_reproduction_cohort_seeding_corpus.py
- tests/unit/combat/test_every_body_is_built_quick.py
- tests/unit/content/test_skill_requirements.py
- tests/unit/content/test_skills.py
- tests/unit/content_semantics/test_birth_rank_readers.py
- tests/unit/content_semantics/test_birth_talent.py
- tests/unit/core/test_birth_record_world_seed.py
- tests/unit/core/test_md5_ids_are_not_for_security.py
- tests/unit/core/test_pregnancy_state.py
- tests/unit/domains/campaigns/test_carry_forward_birth_gift.py
- tests/unit/engine/test_canonical_digest_equals_reference.py
- tests/unit/engine/test_checkpoint_birth_gift.py
- tests/unit/engine/test_checkpoint_group_fields.py
- tests/unit/engine/test_checkpoint_schema.py
- tests/unit/engine/test_fight_record.py
- tests/unit/engine/test_hash_scheduler.py
- tests/unit/engine/test_out_of_breath.py
- tests/unit/engine/test_proof_digest_contract.py
- tests/unit/engine/test_replay_chunks_are_reproducible.py
- tests/unit/entities/test_newborn_build.py
- tests/unit/entities/test_newborn_home.py
- tests/unit/observability/test_meals_births_and_deaths_as_events.py
- tests/unit/observability/test_review_record.py
- tests/unit/perf/test_benchmark_record.py
- tests/unit/perf/test_long_run_record.py
- tests/unit/perf/test_proof_digest_populated_parity.py
- tests/unit/progression/test_genetics.py
- tests/unit/progression/test_learning_offered_skills.py
- tests/unit/progression/test_level_up_and_stat_scaling.py
- tests/unit/progression/test_level_up_growth.py
- tests/unit/progression/test_lifecycle.py
- tests/unit/progression/test_own_reach_survives_a_recompute.py
- tests/unit/progression/test_points_a_level.py
- tests/unit/progression/test_progression_settings_in_data.py
- tests/unit/quest/test_progression_lifecycle.py
- tests/unit/tools/test_mechanism_registry_completeness_check.py
- tests/unit/world/test_births.py
- tests/unit/world/test_every_created_body_has_a_birth_gift.py
- tests/unit/world/test_every_created_body_has_a_start_of_life.py
- tests/unit/world/test_world_dynamics.py

## Completion Summary
Every body is born with a rank, by chance or after one parent, and the rank adds points to each level. The six unused growth multipliers of birth are gone. The review page shows the rank and a potential score; no creature reads either. Joined with TCK-20261227-SKILLS-BY-NATURE-AND-NEED in one pull request (rpg-private#2 8273701931). Left: birth traits, for founders and by inheritance, have their own tickets.
