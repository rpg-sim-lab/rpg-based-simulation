---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20270101-FOUNDERS-CARRY-THE-TRAITS-OF-THEIR-ARCHETYPE
phase: done
date: 2027-01-01
tags: []
---

# TCK-20270101-FOUNDERS-CARRY-THE-TRAITS-OF-THEIR-ARCHETYPE

## Title
Founders of a world carry the traits of their archetype

## Status
DONE

## Tier
standard

## Type
fix

## Priority
P1

## Route
R3

## Estimate
files 5; src <50; layers 2

## Request Summary
A creature placed when a world is compiled has none of the traits its archetype declares; one spawned later has them. So a mage that stood there from the start has no feeling for magic. This is step 0 of TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR, taken out as the first part of TCK-20270101-HOW-A-CREATURE-STRIKES-EPIC, whose skills ask for these traits.

## Scope
1. A founder gets the traits of its population's profile, from the same source and by the same rule as its coin and items.
2. Fireball asks for a feeling for magic beside wits.

## Out of Scope
Random birth traits; a trait for a camp's creatures whose population has no profile; what a creature has already learned.

## Acceptance Criteria
- In a compiled world every founder's traits equal its profile's; a founder mage and a spawned mage of one archetype have the same traits.
- At the same level-up the mage learns Fireball and a farmer does not, in the real kernel, with a control.
- A population without a profile changes nothing.
- No trait id of the catalogue is a word another reader of a body's traits looks for.
- A saved body that knows Fireball keeps it.

## Related Tickets
- TCK-20270101-HOW-A-CREATURE-STRIKES-EPIC
- TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR (the random birth traits stay there)
- TCK-20261227-SKILLS-BY-NATURE-AND-NEED (done; what a skill requires exists since then)

## Related Docs
- docs/mechanics/01_entity_anatomy.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20270101-FOUNDERS/

## Related Code Areas
the making of a founder in world building; the skills data

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
Nothing new is stored: a founder's traits go into the trait set a body already has, once, when the world is compiled.

## Problem
A founder has none of the traits its archetype declares, while a body spawned later has them.

## Approach
The function that reads a population's profile for its coin and items hands its traits to the builder too.

## Revert Path
Revert the pull request; bodies compiled meanwhile keep their traits, which nothing else needs changed.

## Implementation Notes
- `src/worldbuilding/founder_content.py`: the one function that reads a population's profile hands its traits to the builder beside its coin and items. No profile, or an empty list, leaves the builder untouched. The spawner and the archetype factory are unchanged.
- `data/content/progression/skills.yaml`: Fireball also requires `{trait: magic_sensitive}`.
- Docs: chapter 01 (a founder's start; Fireball's requirement) and the same requirement line in `docs/mechanics/attribute_progression_contract.md`. Parity ledger and divergence note wait for the milestone (#1093 8024911069).
- Tests restated, because they stated the old rule (medium wits alone learns Fireball):
  - `test_skill_requirements.py::test_the_shipped_rows_require_what_the_table_says`: the row now lists the trait.
  - `test_learning_offered_skills.py::test_the_order_of_the_offers_does_not_matter`: the goblin is given the trait, so both offers are still ordered.
  - `test_learning_offered_skills.py::test_learnable_names_no_source_and_no_level`: the facts carry the trait; without it nothing is learnable.
- No pinned hash was recorded again: none failed in the runs below, and the hash rule's pin (version 9) did not move.

## Test Summary
- On the finished code of the delivery (82e724750f): every scene, architecture and static test, 1,922 passed, 1 expected failure, mypy clean. Every unit test: 20,183 passed; one list of known gate failures named a closed ticket (mended), and the picture tests at the end of that long job ran out of time (not related).
- The integration list ran on the code before main with the stamina change was taken in: 2,650 passed, 1 known slow failure. The PR's CI runs unit, integration and scene lanes on the final head.
- Twelve worlds with four seeds each before and after; the table is in the PR.

## Files Changed
- data/content/combat/blow_settings.yaml
- data/content/entities/combat_profiles.yaml
- data/content/entities/entity_archetypes.yaml
- data/content/entities/normal_attacks.yaml
- data/content/entities/stat_profiles.yaml
- data/content/entities/weapon_types.yaml
- data/content/foundation/traits.yaml
- data/content/living/species.yaml
- data/content/progression/skills.yaml
- data/content/world/items.yaml
- docs/guidelines/intentional_divergences.md
- docs/mechanics/01_entity_anatomy.md
- docs/mechanics/02_combat_laws.md
- docs/mechanics/04_strategic_cognition.md
- docs/mechanics/attribute_progression_contract.md
- docs/mechanics/content_usage_matrix.md
- docs/observability/cause_record.md
- docs/observability/review_record.md
- docs/world_rules/foundations/capacity.md
- src/content/blow_settings.py
- src/content/matrix.py
- src/content/normal_attack_checks.py
- src/content/profile_lookups.py
- src/content/reference_graph.py
- src/content/repository.py
- src/content/resolver.py
- src/content/schema.py
- src/content/skill_checks.py
- src/content/skills.py
- src/content/validator.py
- src/core/action_record.py
- src/core/builder.py
- src/core/equipment.py
- src/core/update_models/combat.py
- src/domains/campaigns/survivor_rebuild.py
- src/domains/combat_engagement/power.py
- src/engine/apply.py
- src/engine/blow_choice.py
- src/engine/blow_numbers.py
- src/engine/checkpoint_fields.py
- src/engine/combat.py
- src/engine/domain/combat_actions.py
- src/engine/engagement_hold.py
- src/engine/evolution.py
- src/engine/gear_offer.py
- src/engine/pipeline_phases/actions.py
- src/engine/pipeline_phases/kind_experience.py
- src/engine/power_judgement.py
- src/engine/rpg_depth.py
- src/engine/swing.py
- src/engine/wear.py
- src/entities/archetype_factory.py
- src/entities/checked_builder.py
- src/observability/cause_record.py
- src/observability/review_record.py
- src/observability/shapers/combat.py
- src/observability/tick_facts.py
- src/progression/leveling.py
- src/systems/world_systems/generator.py
- src/worldassembly/entity_spawner.py
- src/worldassembly/models.py
- src/worldassembly/resolver.py
- src/worldbuilding/compiler.py
- src/worldbuilding/founder_content.py
- tests/integration/content/test_a_kind_declared_only_in_content_perceives_eats_and_fights.py
- tests/integration/observability/test_starving_wounded_merchant_eats_through_the_real_kernel.py
- tests/mechanic_scenarios/test_a_founder_mage_learns_fireball_and_a_farmer_does_not.py
- tests/mechanic_scenarios/test_a_staff_keeps_a_casters_reach.py
- tests/mechanic_scenarios/test_a_wolf_and_an_orc_strike_in_their_own_way.py
- tests/mechanic_scenarios/test_a_wounded_archer_keeps_its_reach.py
- tests/mechanic_scenarios/test_an_apprentice_casts_before_the_wolf_reaches_it.py
- tests/mechanic_scenarios/test_conflict04_fighter_holds_between_blows.py
- tests/mechanic_scenarios/test_magic_meets_spirit_not_armour_through_the_real_tick.py
- tests/mechanic_scenarios/test_the_event_file_names_the_attacker.py
- tests/mechanic_scenarios/test_the_weapon_in_the_hand_decides_the_normal_attack_through_kernel.py
- tests/unit/combat/test_magic_attack_and_defence.py
- tests/unit/combat/test_natural_strikes.py
- tests/unit/combat/test_ordinary_blow_row.py
- tests/unit/combat/test_own_magic.py
- tests/unit/content/normal_attack_table.txt
- tests/unit/content/test_layered_catalog.py
- tests/unit/content/test_normal_attack_gear_choice.py
- tests/unit/content/test_normal_attack_of.py
- tests/unit/content/test_normal_attack_rows.py
- tests/unit/content/test_normal_attack_table.py
- tests/unit/content/test_resolvers.py
- tests/unit/content/test_skill_requirements.py
- tests/unit/content/test_skills.py
- tests/unit/content/test_special_attack_rows.py
- tests/unit/core/test_catalog_fallback.py
- tests/unit/core/test_registry_bridge.py
- tests/unit/engine/test_combat_actions_learning_wiring.py
- tests/unit/engine/test_power_judgement_normal_attack.py
- tests/unit/entities/test_bodies_begin_with_their_kinds_skills.py
- tests/unit/observability/test_cause_record.py
- tests/unit/progression/test_learning_offered_skills.py
- tests/unit/tactical/test_no_strike_on_sight_and_the_lethal_blow.py
- tests/unit/tactical/test_surv07_hunt_project_grid.py
- tests/unit/tools/test_mechanism_registry_completeness_check.py
- tests/unit/world/test_every_created_body_has_a_start_of_life.py
- tests/unit/worldassembly/test_archetype_preservation.py
- tests/unit/worldassembly/test_assembly.py
- tests/unit/worldbuilding/test_founders_carry_their_archetypes_traits.py
- tools/generate_content_inventory.py
- tools/test_architecture/rpg_gate_known.yaml
- data/worlds: 118 files of the rebuilt worlds

## Completion Summary
A population's profile hands its traits to the founders, as it does at every other way a body is made, and Fireball asks for a feeling for magic as well. First part of the strike delivery.
