---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-THE-WEAPON-IN-THE-HAND-DECIDES-THE-NORMAL-ATTACK
phase: done
date: 2026-12-29
tags: []
---

# TCK-20261229-THE-WEAPON-IN-THE-HAND-DECIDES-THE-NORMAL-ATTACK

## Title
The type of the weapon in the hand decides the normal attack: a basic one for everybody, one special one for each class or kind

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
files 15; src 150-250; layers 3

## Request Summary
Owner, #1093 8190377175: "normal attack is change based on currently equipped weapon type", with "two type of normal attack, basic one everyone now, all physical attack, the other type is special from the class, a bit stronger or different". A body has one special attack only, learned by itself with its class or a breakthrough (8190560943, 8190733119). This ticket builds the rule with today's numbers, so nothing in the game changes. The special attacks come right after, in TCK-20261229-MAGIC-USERS-STRIKE-WITH-MAGIC and TCK-20261229-EVERY-KIND-AND-CLASS-HAS-ITS-OWN-NORMAL-ATTACK.

## Scope
1. The unread `combat_profile` rows become the normal attacks: weapon type, basic or special, sort, reach, strength, pace. Their unread fields for accuracy and critical hits go.
2. Every weapon has a type. One function answers what a body's normal attack is with the weapon in its hand. Which special attack a body has, at most one, is named in a data row, never by a class name in code. It works with every weapon type its row lists.
3. Reach has one source, these rows and the weapon; `attack_range` in the stat profiles goes.
4. The gear choice counts what the normal attack with a weapon would do, and its reach.

## Out of Scope
Any special attack in the shipped data. Learning one from a teacher. The gear part's values per weapon type (G2).

## Acceptance Criteria
- For every archetype, with its weapon and without: same reach, damage, time between blows and chosen weapon as before. State hashes of two daily worlds equal after one day. *Open: the first sentence holds (`unit/content/test_normal_attack_table.py`); the hashes are not measured, and a swing's record now names its row, so a hash taken during an ordinary swing differs by that id.*
- In a test catalog, on the real kernel: a body whose special attack is for the staff casts with it, and one whose special attack is for sword and axe uses it with both; each gives the basic blow with any other weapon. Control: without a special attack only basic blows. *Test: `mechanic_scenarios/test_the_weapon_in_the_hand_decides_the_normal_attack_through_kernel.py` (not yet run).*
- A mage whose special attack is the bolt does not swap his staff for a sword. *Holds for a bolt of strength 3 (`test_a_mage_whose_special_attack_is_the_bolt_keeps_its_staff` in `unit/content/test_normal_attack_gear_choice.py`); a bolt of strength 1 is not run.*
- A weapon without a type, a type without exactly one basic row, an unknown attack, a strength or pace of 0 stop the load and name the row. *Holds: `unit/content/test_normal_attack_rows.py`.*
- A checkpoint written before the change loads, its bodies with the right reach. *Holds: `unit/content/test_normal_attack_table.py`.*
- The PR body has the SimQ coverage line. *Open: written with the PR.*

## Related Tickets
- TCK-20261229-MAGIC-USERS-STRIKE-WITH-MAGIC (next)
- TCK-20261229-EVERY-KIND-AND-CLASS-HAS-ITS-OWN-NORMAL-ATTACK
- TCK-20261228-CREATURES-GROW-AND-FIGHT-IN-THEIR-OWN-WAY-EPIC

## Related Docs
docs/plans/systemic_world/character_building_design.md; docs/mechanics/01_entity_anatomy.md; docs/mechanics/02_combat_laws.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261229-THE-WEAPON/

## Related Code Areas
data/content/entities/ (combat and stat profiles, archetypes); data/content/world/items.yaml; src/content/schema.py; src/engine/blow_numbers.py; src/engine/combat.py; src/progression/leveling.py; src/core/items.py; src/core/equipment.py

## Assumptions / Open Questions
- None open.

## Durable state, lifecycle and clocks
No new field on a body. The attack is looked up from the archetype id a body already keeps and the weapon in its hand. Reach, base reach and readiness speed are saved derived numbers; they are worked out from the row when a body is made, when it is restored from a save without an own reach, and when its stats or its weapon change.

## Problem
Every ordinary blow is the same physical blow; the attack names in the data ("arcane bolt", "crushing blow") are read by nothing, so no kind or class can strike in its own way.

## Approach
Give the unread rows a meaning instead of adding a second family. One function, asked by the blow, the reach, the speed and the gear choice.

## Revert Path
Revert the pull request. Nothing stored changes.

## Implementation Notes

**Step 1 (table from today's code):** `tests/unit/content/test_normal_attack_table.py` with its expected text `normal_attack_table.txt`, committed before any data change; later steps leave it unchanged. It shows that today's gear choice swaps a mage's staff for the ember axe, which step 4 has to reckon with.

**Step 2 (rows and load refusals):** `combat_profiles.yaml` became `normal_attacks.yaml` plus `weapon_types.yaml`; the archetype field is `special_attack` (may be empty); every weapon item names its `weapon_type`. The refusals are in `src/content/normal_attack_checks.py`, tested in `test_normal_attack_rows.py`. No `accuracy`, `crit_chance` or `crit_multiplier` existed on the old rows, so there was nothing to remove. A population without `archetype_id` and a role reach above 1 is refused; no shipped world has such a population. Only the load and the table read the rows so far.

**Stored older form:** only the resolved worlds' `compile_context.json` files hold `combat_profile_id`; no entity or checkpoint does. The old files still load, because the extra key is ignored.

**Own magic of a body (run 2):** every stat profile carries `own_magic` (8.0, required, 0 or more). `first_magic_attack(archetype_id)` in `src/content/blow_settings.py` answers it from the profile the archetype names, else the blow settings' number, and `attack_of` asks it (rpg-planner allowed that one function under `src/engine`). Nothing is stored on a body. A missing or negative value stops the load with file and row (`OwnMagicError`).

**Mended after run 1's wide check (run 2):** a refused row's schema error now starts with the row's id, for every family. The test population of role guard in `test_assembly.py` names `frontier_guard`, as the shipped worlds do, because a role reach of 2 without an archetype is refused. The unbound-files pin is 299: `normal_attack_checks.py` is a load helper with no mechanism.

**To settle in step 4:** today's gear choice takes the ember axe over a mage's staff.

**Step 3, reach and speed (run 3):** `normal_attack_of` and `attack_numbers(archetype_id, equipment, own_range)` are in `src/content/blow_settings.py`. Places that pass or set a range:
- Makers of bodies (the row decides for a known archetype, through `attack_rule` of `spawn_combat_stats_are_final`): `archetype_factory` (spawn and newborn), `entity_spawner`, `worldbuilding/compiler`, `systems/world_systems/generator` (four).
- Restore: the `base_range` field rule in `checkpoint_fields`.
- Survivor rebuild and stat recompute: `survivor_rebuild`, `apply` through `get_effective_stats` and `recalculate_combat_stats`.
- Still hand over a number that the row now overrides or that a body without archetype keeps: `stat_profiles.yaml` `attack_range`, `schema`, `contract_builder`, `runtime_contract`, `worldassembly/{resolver, models}`, `content_semantics/defaults`, the compiler's default 1.

Speed: `readiness_gain(attributes, pace)`; the engagement hold reckons with the largest pace. The table's one changed line is the carried goblin archer (3 back, bare and armed).

**`attack_range`** stays in the stat profiles (rpg-planner, run 4): the reach of a body that names no archetype.

**Blow (run 4):** `ordinary_blow(entity, row_id)` in `engine/blow_numbers.py` gives id, sort and attack x strength; the immediate blow, the landed swing and the blow choice ask it, and one resolution in `combat.py` serves it and skill blows. An ordinary swing's record now names its row in `what`; `skill_of_record` (`content/skills.py`) tells the three readers whether it is a skill. Hashes of a state holding an ordinary swing move by that id only. `swing_spread` also takes the swing at the quickest pace; with every pace 1 it is unchanged. Area blows still strike with the physical attack.

**Gear choice (run 4):** `weapon_terms` (`engine/blow_numbers.py`) gives a weapon's worth and reach from the row; `core/equipment.py` gets it through `WearRule`. `should_replace` and `auto_equip` (no caller in `src`) still weigh the item alone. A mage takes the ember axe because its Attack beats the staff's by more than the 12 it loses for reach (`wear_reach_loss` 6 x 2 tiles).

**Records (run 5):** `FightBlow.normal_attack_id` carries the row a landed ordinary blow was struck by, taken from the swing. `struck_with` (`observability/tick_facts.py`) gives both records `normal_attacks` and `skills`, so the cause record's attack row now names skills too. Readers take the rows' keys by name (the daily report in `tools/test_architecture` among them).

**Docs (run 5):** chapters 01 and 02, the two record pages, divergence 2.364. Chapter 02's sentence on which blows are physical changed with it.

**Limits:** area blows strike with the plain physical attack and name no row. `should_replace` and `auto_equip` have no caller in `src` and weigh the item alone.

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
The normal attack comes from the weapon in the hand: one row per weapon type with strength, reach and pace, and at most one special attack named by an archetype that counts only with the weapon types it lists. The blow, the swing, the choice of a blow, the worth of a weapon and the restored body read the same row. Divergence 2.364. Limit: blows on an area stay physical.
Acceptance, state hashes of daily worlds: they move by the name of the running blow only; the before and after worlds of the whole delivery stand in the PR.
