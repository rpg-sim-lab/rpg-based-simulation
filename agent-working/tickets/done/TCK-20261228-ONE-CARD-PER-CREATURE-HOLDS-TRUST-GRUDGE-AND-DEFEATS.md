---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261228-ONE-CARD-PER-CREATURE-HOLDS-TRUST-GRUDGE-AND-DEFEATS
phase: done
date: 2026-12-28
tags: []
---

# TCK-20261228-ONE-CARD-PER-CREATURE-HOLDS-TRUST-GRUDGE-AND-DEFEATS

## Title
What a creature thinks of another stands on one card

## Status
DONE

## Tier
standard

## Type
refactor

## Priority
P1

## Route
R3

## Estimate
files 20; src 150-300; layers 3

## Request Summary
Part 3b of the milestone page "Creatures grow and fight in their own way", approved by the owner on 2026-12-28 (#1093 8142743587). Memory design v2, step 2a (#1093 8138663775). Trust, grudge, feelings, defeats and sworn enemies stand in separate records today.

## Scope
1. One card per creature: trust, grudge, how well I know it, how often it beat me, what it is to me; when last renewed. ("How sure and from whom" comes with the telling step, which gives it a writer and a reader.)
2. The same numbers are read by the same decisions, through one read function; nothing else walks through the store.
3. Limit 16, the same for every kind, one row in data. The weakest goes first. Family and sworn enemies are not pushed out by strangers.
4. The old records go in the same change; an old checkpoint loads and keeps what it held.

## Out of Scope
Fading (step 3), the strength estimate (3c), telling others about creatures, any little case without visible value in the simulation (owner, 8138663775).

## Acceptance Criteria
- Two neighbours after a blow: the same decisions as before the change while no more than 16 creatures are known.
- No memory record is left without a limit, a writer and a decision that reads it.
- Real kernel, default flags, two kinds or more, a final result and a control.
- Its first values stand in data, conditions included; a row picks conditions the code knows by name and holds no formula (#1093 8142474941).
- Its content covers every kind in the daily worlds, or one line says why a kind has none.
- The PR body has the Watch / Wrong if line and the SimQ coverage line; the daily batch after it is read.

## Related Tickets
- TCK-20261229-A-LONG-FEUD-MAKES-A-SWORN-ENEMY (its own PR right after this one)
- TCK-20261228-TRUST-IS-STORED-ON-ONE-SCALE-AND-READ-ON-ANOTHER (goes first)
- TCK-20261207-COGNITION-C4-BODIES-HOLD-TYPED-BELIEFS-ABOUT-OTHER-BODIES-AND-TELL-THEM (its record of beliefs becomes this card)

## Related Docs
docs/plans/systemic_world/memory_foundation_design.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261228-ONE-CARD-PER-CREATURE-HOLDS-TRUST-GRUDGE-AND-DEFEATS/

## Related Code Areas
src/core/cognition.py; the social and strategic records and their readers (list at the plan)

## Assumptions / Open Questions

- The choice of a partner takes the higher of trust and feeling, so a body with a bad feeling toward another still counts it as neutral there. That changes behaviour and is its own small ticket after this one: TCK-20261229-A-BAD-FEELING-LOWERS-A-PARTNERS-TRUST (rpg-planner, 2026-12-29). Here the choice stays as it is.
The decisions are at the end of the plan: how the weakest is ranked, and that "how sure and from whom" waits for the telling step.
The later "told beliefs" acceptance value 0.3 must say which scale it is on: a stranger passes on the share (0.5) and fails on the stored scale (0).

## Durable state, lifecycle and clocks
A new durable record that replaces the present ones: one owner module, written on a change only, a renewal at most every 50 ticks, limit in data. Needs the design-fit review on the plan.

## Problem
Eight records speak of one creature, some without a limit, and no decision sees them together.

## Approach
Plan with a table of every present writer and reader first.

## Revert Path
Revert the PR; its rows and its code go together.

## Implementation Notes
- Steps 1 and 2 of the plan are built: the settings row; `CreatureCard`, `card_of` and `cards_of` over the old records, and the engine's and systems' readers. Choices are in plan.md, "As built, steps 1 and 2".
- Step 3 is built: the domains' and output readers, the dead reads gone (`fam`, `PartnerCandidate.relationship_score`), the fence renamed to `test_creature_cards_are_read_in_one_place.py`.
- Steps 4 and 5 are built: `tests/helpers` and `tests/unit/social` build and read cards. Kept on the old names until step 9: the `check_nemesis_promotion` tests (and the `grudge_history` keyword of `make_entity` for them), the `familiarity_delta` test, the `SocialBond` tests and the canonical-dict read of the refusal count.
- Step 6 is built: the unit tests of `domains`, `strategic`, `ai`, `cognition` and `tactical` build and read cards; no old record name is set or read there.
- Step 7 is built: the unit tests of `core`, `engine`, `combat`, `kernel`, `world`, `progression`, `observability` and `resource` build and read cards. Kept on the old names until step 9: the hash and checkpoint tests.
- Step 8 is built: the integration, scene, perf and simulation quality tests build and read cards. Kept on the old names until step 9: `test_import_compatibility.py` (`SocialBond`) and the `check_nemesis_promotion` corpus test.
- Step 9 is written (b8ebc8b282): `SocialComponent.cards` is the stored record, proof digest v7, old checkpoints are converted. Open until check q1214 is read and the v7 fixture digest is pinned in `test_proof_digest_contract.py`.
- Steps 10 and 12 are built: the limit of 16 with the family mark and the tick on every naming update, and the scene. Choices are in plan.md, "As built, step 10" and "step 12".
- Step 13 is written: mechanics, engine, core and domain docs, divergence 2.335, the hash scheme docs, stale docstrings. Choices are in plan.md, "As built, step 13".
- Left: the equality run again after step 10.
- Equality of steps 1 to 9 (planner, 2026-12-30): two worlds (frontier_living_world, frontier_extended, seed 42, 7,200 ticks), the state hash every 50 ticks with the cards written back as the old records. Old code against new code: 290 of 290 equal, and the counts of known creatures are the same. At the end of the run 5 of 63 and 11 of 77 bodies know more than 16 creatures, the most 24 (host jobs q1212, q1216).

## Test Summary
- q1275 (b62884f2af, before the merge of the idle body and the door): 9,924 passed, 4 skipped, mypy 0. Decisions, strategy, tactics, all scenes, the kernel's checkpoint and digest tests.
- Same results as before: q1264 against q1212, the cards written back as the old records gave the same state hash at 290 of 290 points in two worlds over 7,200 ticks each, with the choice between two equal heirs set as before. With the new choice (the later changed card wins an exact tie) the worlds part at tick 700 and 1,450 (q1240); nothing else differs.
- Scene (human, wolf; control with the limit lifted): a body with 16 cards is struck by a stranger, remembers it and forgets its weakest acquaintance, not its child.
- Speed at 500 creatures, old against new code: q1265 and q1266; the numbers are in the pull request.

## Files Changed
- data/content/social/creature_card_settings.yaml
- docs/architecture/performance_optimization_decisions.md
- docs/core/dirty_state_and_dependency.md
- docs/core/entities.md
- docs/core/update_intents.md
- docs/engine/architecture.md
- docs/engine/contracts/substrate_baseline_contract.md
- docs/engine/deterministic_execution.md
- docs/engine/known_limitations.md
- docs/guidelines/intentional_divergences.md
- docs/mechanics/01_entity_anatomy.md
- docs/mechanics/02_combat_laws.md
- docs/mechanics/04_strategic_cognition.md
- docs/mechanics/05_world_evolution.md
- docs/mechanics/07_social_political_dynamics.md
- docs/mechanics/content_usage_matrix.md
- docs/performance/baseline_invalidation_ledger.md
- docs/performance/benchmark_identity_schema.md
- docs/performance/wall_clock_inventory.json
- docs/performance/wall_clock_inventory.md
- docs/simulation/domains/adventure_contract.md
- docs/simulation/domains/social_memory_contract.md
- docs/simulation/social_systems_contract.md
- docs/world_rules/social-lineage/lineage-descent.md
- docs/world_rules/social-lineage/social-relations.md
- src/api/presenters/state_presenter.py
- src/certification/scenarios.py
- src/content/creature_card_settings.py
- src/content/matrix_settings.py
- src/content/repository.py
- src/content/settings_schema.py
- src/core/builder.py
- src/core/canonical_strata.py
- src/core/creature_cards.py
- src/core/models/social.py
- src/core/state.py
- src/core/trust.py
- src/core/update_models/social.py
- src/domains/adventure/generator.py
- src/domains/campaigns/orchestrator.py
- src/domains/campaigns/social_memory.py
- src/domains/combat_engagement/service.py
- src/domains/cooperation/evaluators.py
- src/domains/cooperation/phase.py
- src/domains/cooperation/providers.py
- src/engine/apply.py
- src/engine/checkpoint.py
- src/engine/checkpoint_fields.py
- src/engine/checkpoint_schema.py
- src/engine/cognition.py
- src/engine/combat.py
- src/engine/decision/decide.py
- src/engine/domain/core_actions.py
- src/engine/perceived_neighbours.py
- src/observability/event_extractor.py
- src/observability/shapers/social.py
- src/perf/benchmark_record.py
- src/replay/fingerprint.py
- src/systems/lifecycle_systems/lifecycle.py
- src/systems/social_systems/appraisal.py
- src/systems/social_systems/contracts.py
- src/systems/social_systems/memory.py
- src/systems/social_systems/party_composition.py
- src/systems/social_systems/relationships.py
- src/systems/strategic_systems/intelligence.py
- src/world/mate_gate.py
- tests/helpers/domain.py
- tests/helpers/entities.py
- tests/integration/campaigns/test_mid_episode_grief_trigger.py
- tests/integration/domains/cooperation/test_cooperation_pipeline_phase.py
- tests/integration/optimization/test_component_patch_apply_parity.py
- tests/integration/scenarios/test_demographics.py
- tests/integration/scenarios/test_social_cooperation_scenarios.py
- tests/integration/scenarios/test_social_memory.py
- tests/mechanic_scenarios/test_a_body_asks_the_one_it_trusts_more.py
- tests/mechanic_scenarios/test_a_body_keeps_one_card_per_creature.py
- tests/mechanic_scenarios/test_a_helper_walks_to_the_told_place.py
- tests/mechanic_scenarios/test_a_skill_blow_counts_like_a_plain_blow_through_the_real_tick.py
- tests/mechanic_scenarios/test_act_proposal_origin_rule_through_the_real_tick.py
- tests/mechanic_scenarios/test_combat_death_trace_encounterability.py
- tests/mechanic_scenarios/test_succession_heir_selection_value_differential.py
- tests/mechanic_scenarios/test_the_struck_body_lends_no_ally_bonus_through_the_real_tick.py
- tests/perf/test_social_cooperation_budget.py
- tests/refactor/test_import_compatibility.py
- tests/simulation_quality/test_faction_change_bond_preservation_corpus.py
- tests/simulation_quality/test_marriage_trust_gate_corpus.py
- tests/simulation_quality/test_relationship_role_grudge_corpus.py
- tests/simulation_quality/test_team_up_trust_gate_corpus.py
- tests/static/test_creature_cards_are_read_in_one_place.py
- tests/static/test_trust_is_read_in_one_place.py
- tests/unit/ai/goals/test_agreed_task_scorer.py
- tests/unit/ai/goals/test_social_contract_goal_scorer.py
- tests/unit/cognition/test_information_seeking.py
- tests/unit/combat/test_bond_synergy_needs_the_strikers_side.py
- tests/unit/combat/test_combat_ecology.py
- tests/unit/content/test_creature_card_settings.py
- tests/unit/core/test_creature_cards.py
- tests/unit/core/test_entity_integrity.py
- tests/unit/core/test_grief_triggers.py
- tests/unit/core/test_p1_semantic_hardening.py
- tests/unit/core/test_trust.py
- tests/unit/domains/cooperation/test_candidate_index_differential.py
- tests/unit/domains/cooperation/test_cooperation_decision_service.py
- tests/unit/domains/cooperation/test_partner_candidate_provider.py
- tests/unit/domains/cooperation/test_partner_fit_evaluator.py
- tests/unit/domains/cooperation/test_party_objective_alignment.py
- tests/unit/domains/cooperation/test_told_task.py
- tests/unit/domains/faction/test_faction_sentiment.py
- tests/unit/engine/canonical_reference.py
- tests/unit/engine/test_canonical_digest_equals_reference.py
- tests/unit/engine/test_checkpoint_creature_cards.py
- tests/unit/engine/test_checkpoint_group_fields.py
- tests/unit/engine/test_checkpoint_schema.py
- tests/unit/engine/test_fight_record.py
- tests/unit/engine/test_hash_scheduler.py
- tests/unit/engine/test_perceived_neighbours.py
- tests/unit/engine/test_proof_digest_contract.py
- tests/unit/engine/test_side_is_only_reason.py
- tests/unit/kernel/test_grief_trigger_drain.py
- tests/unit/observability/test_event_extractor_contract_milestone.py
- tests/unit/observability/test_event_extractor_social_memory.py
- tests/unit/observability/test_event_shapers_social.py
- tests/unit/perf/test_benchmark_record.py
- tests/unit/perf/test_long_run_record.py
- tests/unit/perf/test_proof_digest_populated_parity.py
- tests/unit/progression/test_lifecycle.py
- tests/unit/resource/test_resource_v2_boundary.py
- tests/unit/social/test_appraisal_logic.py
- tests/unit/social/test_betrayal_consequence.py
- tests/unit/social/test_clan_appraisal.py
- tests/unit/social/test_contract_lifecycle.py
- tests/unit/social/test_contract_offer_appraisal_and_expiry.py
- tests/unit/social/test_domain_7_social.py
- tests/unit/social/test_marriage.py
- tests/unit/social/test_party_composition.py
- tests/unit/social/test_recruit_moves_no_gold.py
- tests/unit/social/test_recruitment.py
- tests/unit/social/test_rejection_counts_kept.py
- tests/unit/social/test_relationships.py
- tests/unit/social/test_reputation_learning.py
- tests/unit/social/test_social_bonds.py
- tests/unit/social/test_social_contract_expiry_and_betrayal.py
- tests/unit/social/test_social_lifecycle.py
- tests/unit/social/test_social_memory.py
- tests/unit/social/test_social_memory_service.py
- tests/unit/social/test_social_party_regression.py
- tests/unit/social/test_source_trust.py
- tests/unit/social/test_teach.py
- tests/unit/social/test_team_up.py
- tests/unit/social/test_trade.py
- tests/unit/social/test_trust_scale_contract.py
- tests/unit/strategic/test_social_contract_materialization.py
- tests/unit/strategic/test_strategic_social_contracts.py
- tests/unit/tactical/test_attacker_outranks_group_target.py
- tests/unit/tools/test_mechanism_registry_completeness_check.py
- tests/unit/world/test_calamity_magical_demonic_reproduction.py
- tests/unit/world/test_mate_gate.py

## Completion Summary
Trust, grudge, familiarity, defeats, bonds, sworn enemies and refusals about one other creature stand on one card. A body keeps at most 16 cards, with up to 12 places for family and sworn enemies; the limits are data. One writer changes them and one place reads them. Old saves load. The state hash scheme is version 7.
