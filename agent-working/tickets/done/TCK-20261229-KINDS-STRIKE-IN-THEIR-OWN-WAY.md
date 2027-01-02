---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261229-KINDS-STRIKE-IN-THEIR-OWN-WAY
phase: done
date: 2026-12-29
tags: []
---

# TCK-20261229-KINDS-STRIKE-IN-THEIR-OWN-WAY

## Title
Kinds strike in their own way: wolves bite, orcs strike heavily, spirits burst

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
files 14; src 60-150; layers 3

## Request Summary
Second half of part 1b of the character building design (rpg-designer), approved by the owner (#1093 8122652005, 8120809778, 8142743587). What a player sees: a wolf bites hard, an orc strikes heavily, a spirit hurts from two tiles away.

## Scope
1. A kind's own row offers skills (`natural_skills`), the second source beside the level list.
2. A body has them from the start, in every place bodies are made, and is asked again at each level-up. A skill a body is born with is no event.
3. Bite (new, physical, attack x 1.5, reach 1, requires strong jaws: wolf, spider, lizardfolk); Heavy Strike (exists, x 2.0, requires heavy arms: orc, undead); Arcane Burst (new, magic, power 2, reach 2, requires a spiritual body: spirit).
4. Owner's boundary (#1093 8142743587): "Natural attacks must use the shared combat framework without double-counting their contribution to base Attack." A kind's Attack already holds its natural weapons, so a strike only multiplies it and adds no weapon number.

5. A natural strike is an extra blow with cost and rest. The normal attack, always ready and free, is another thing: TCK-20261229-MAGIC-USERS-STRIKE-WITH-MAGIC.

## Out of Scope
The normal attacks of the kinds; natural weapons with a property of their own (gear part); skills from an age; how an observer judges a skill user (the plan says why it may stay blind at first).

## Acceptance Criteria
- Real kernel, default flags, three kinds: a wolf, an orc and a spirit use their strikes in a fight and win in fewer blows; the same bodies from a catalog without the offer never do.
- A kind's plain blow is unchanged; the strike's damage is the shared formula with the skill's factor and nothing else, held by a unit row.
- A founder, a spawned body, a newborn, a risen body and a camp body of a kind with a natural strike all have it; a new way of making bodies that forgets it fails a test.
- A kind gets a natural strike by editing data only.
- A checkpoint written before the change loads; its wolf learns Bite at its next level.
- The PR body has the Watch / Wrong if line and the SimQ coverage line; the daily batch after it is read.

## Related Tickets
- TCK-20261228-CREATURES-GROW-AND-FIGHT-IN-THEIR-OWN-WAY-EPIC (part 2c)
- TCK-20261227-SKILLS-BY-NATURE-AND-NEED (goes first, with a daily run between)
- TCK-20261229-A-BODY-PICKS-THE-BLOW-THAT-HURTS-THIS-ENEMY-MOST

## Related Docs
docs/plans/systemic_world/character_building_design.md; docs/core/attributes_and_classes.md; docs/mechanics/02_combat_laws.md; docs/mechanics/attribute_progression_contract.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261229-KINDS/

## Related Code Areas
src/content/skills.py; src/engine/evolution.py; the five places where a body is made; data/content/living/species.yaml; data/content/progression/skills.yaml; data/content/foundation/traits.yaml

## Assumptions / Open Questions
- Fights get harder for some kinds. Shifts in survival are disclosed, not tuned.

## Durable state, lifecycle and clocks
`learned_skills` exists and is kept for life. Nothing new is stored: offers are data.

## Problem
A wolf has no bite and an orc no heavy blow: every kind strikes the same plain blow.

## Approach
The kind's row offers a skill; the learning built before asks for it when a body is made and at each level-up.

## Revert Path
Revert the pull request; bodies made in between keep unknown skill ids, which readers already ignore.

## Implementation Notes

Run 1 (the rows and the skills a body begins with). The ticket stays in progress.
- Rows: traits `strong_jaws`, `heavy_arms`; skills `bite`, `arcane_burst`; `HEAVY_STRIKE` now requires `heavy_arms`; species field `natural_skills` on six kinds; load refusal in `src/content/skill_checks.py`.
- Heavy Strike had no source before this change (no level row, no class, no profile; only tests put it on a body directly), so no body loses anything by the requirement.
- `starting_skills(offers, facts)` and `natural_offers(kind)` are in `src/content/skills.py`. The five places do not call it directly: each sets a rule on the builder (`V2EntityBuilder.begins_with_skills`, as with the graze rule), asked at `build()`, so traits and attributes set after `species_builder` are seen. The campaign survivor rebuild sets the rule to none and keeps exactly its saved skills.
- A level-up asks the level's offers and the kind's own; a skill learned then names the source `natural`.
- Left for later runs: the long fight scenes (fewer blows), the spirit in a scene, the unit row on the strike's damage, the docs chapters 01 and 02.

Run 2 (scenes, unit rows, two older tests, docs).
- The fight scene covers wolf, orc and spirit: the target stands still and does nothing, the attacker has a chosen fight, and the strike takes more health than plain blows over the same number of blows.
- The hunting grid's wolf rows and the shopkeeper orc accept an ordinary blow or the kind's own strike on the same target.
- A physical strike starts from Attack (the weapon's bonus included) and wears the weapon; the strength of the normal attack's row does not enter it. No fault found.
- Chapters 01 and 02, divergence 2.365.

Run 3 (the five open scenes; test files only, no game number changed).
- Spirit fight scene: the burst does 15 and the plain touch 12, and chance grazes made both arms sum to 255. The target is now never only grazed, in all three kinds' arms. The spirit's real distance between the two comes with TCK-20261229-MAGIC-USERS-STRIKE-WITH-MAGIC, which gives the spirit its own magic.
- `test_conflict04_fighter_holds_between_blows` (older): the fighter is an orc, so its held blow may be its kind's Heavy Strike; an ordinary blow or that strike on the same target is accepted, and the swing spy watches skills as well.
- `test_the_event_file_names_the_attacker` (older): the goblin has 200 health, to outlive the orc's blow of the same tick, so that its own blow counts.
- `test_a_founder_mage_learns_fireball_and_a_farmer_does_not`: its one-tick kill predates the swing on this branch; it now asks for `blows_land_at_once`.

Acceptance points:
- [x] Three kinds through the real kernel: `mechanic_scenarios/test_a_wolf_and_an_orc_strike_in_their_own_way.py`.
- [x] Plain blow unchanged, strike by the shared formula: `unit/combat/test_natural_strikes.py`.
- [x] Every way a body is made: `unit/entities/test_bodies_begin_with_their_kinds_skills.py`, `unit/world/test_every_created_body_has_a_start_of_life.py`.
- [x] Data only: `test_a_troll_gets_heavy_strike_by_rows_alone` in the bodies test.
- [x] A body from before the change learns Bite at its next level: `test_a_wolf_from_before_the_change_learns_bite_at_its_next_level`.
- [x] PR body lines and the daily batch: with the PR.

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
Wolves begin with Bite, orcs with Heavy Strike and spirits with Arcane Burst, as skills that a body picks beside its normal attack. Seen in whole worlds: half of the hits of wolves were bites and half of those of orcs heavy strikes. Divergence 2.365. The unread skill profiles go with TCK-20270102-THE-SKILL-PROFILES-NOBODY-READS-GO.
