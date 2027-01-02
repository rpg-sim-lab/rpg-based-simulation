---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261229-MAGIC-USERS-STRIKE-WITH-MAGIC
phase: done
date: 2026-12-29
tags: []
---

# TCK-20261229-MAGIC-USERS-STRIKE-WITH-MAGIC

## Title
Mages cast, guards slash: the first special attacks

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
files 11; src 50-120; layers 3

## Request Summary
Owner decisions #1093 8190171697 (magic users have a magic normal attack, not one shared by all), 8190196270 (other classes too) and 8190377175 (the equipped weapon type decides: a basic physical attack for everybody, and a special one from the class, "a bit stronger or different"; a warrior uses a staff as a bat; with a sword he "get slash or something"), 8190560943 and 8190733119 (one special attack per body; a warrior who has learned magic keeps his slash and casts spells as extra skills). Today no mage, shaman, druid or spirit casts: every ordinary blow is physical. TCK-20261229-THE-WEAPON-IN-THE-HAND-DECIDES-THE-NORMAL-ATTACK builds the rule; this ticket fills it for the magic users and the slash of guard and hero; the others follow in TCK-20261229-EVERY-KIND-AND-CLASS-HAS-ITS-OWN-NORMAL-ATTACK.

## Scope
1. Eight special attacks: spark (apprentice), arcane bolt (mage), moon ray (moon cult sorcerer), thorn shot (druid), water jet (lizardfolk shaman), all with a staff; cold touch (spirit) and dragon fire (dragonkin) with the own body; slash (guard and hero) with a sword or an axe.
2. A staff in the hand of somebody whose special attack is not for the staff is a club: reach 1.
3. Fireball reaches 4 tiles, and arcane mage, sorcerer, shaman and druid know it from the start. The apprentice does not.
4. The estimate of strength in a fight counts the normal attack a body really has.
5. A body's own magic (what its magic attack starts from) becomes a value of its stat profile; the row's strength holds only the character of the attack.

## Out of Scope
Special attacks of the other kinds and classes (next ticket). Learning one from a teacher. The gear part's values per weapon type (G2). Burning, slowing, poison. Bows for goblin archers (M5). A staff that strengthens magic (9b). Magic users keeping their distance (M5).

## Acceptance Criteria
- Real kernel, default flags: a rested druid and mage, made by the production paths, each fight an approaching wolf and BEGIN their first cast before it is beside them (a cast takes time and the wolf walks on, so it may land after that). The apprentice (reach 2) casts its spark from two tiles at a farmer that stands still; a wolf coming at it crosses two tiles before it begins, which is right for the shortest magic. A spirit strikes a standing farmer only beside it: a wolf and a spirit, both wild, have no reason to fight. Each uses the attack its row names. Control: the same bodies without their special attack strike physically and at reach 1.
- Two casters with the same body and different rows differ in reach and in the ticks between blows as their rows say.
- Every archetype without a special attack has the same reach, damage and time between blows as before, held by one table test; the only listed difference is a staff used as a club (reach 1).
- A mage casts with a staff, strikes physically with a sword or empty hands, and does not swap his staff for a sword. A guard clubs with a staff and slashes with a sword.
- A guard who has learned Fireball casts it at a foe in heavy armour, where it hits harder, and slashes at a lightly armoured one; between casts he slashes, and with a staff in the hand he clubs. A strong body that hits harder with its slash does not cast: that is the blow choice.
- A starting skill whose requirement the archetype does not meet stops the load and names the row.
- A checkpoint written before the change loads; its mage casts.
- The PR body has the Watch / Wrong if line and the SimQ coverage line.

## Related Tickets
- TCK-20261229-THE-WEAPON-IN-THE-HAND-DECIDES-THE-NORMAL-ATTACK (must be merged first)
- TCK-20261229-EVERY-KIND-AND-CLASS-HAS-ITS-OWN-NORMAL-ATTACK (after)
- TCK-20261228-CREATURES-GROW-AND-FIGHT-IN-THEIR-OWN-WAY-EPIC
- TCK-20261229-KINDS-STRIKE-IN-THEIR-OWN-WAY (goes first: skills from the start, in every place a body is made)
- TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR (its step 0 goes first: founders get the traits of their archetype)
- TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING (a caster stands for half of its time between blows)
- TCK-20261228-A-BODY-JUDGES-A-FIGHT-WITH-THE-SKILL-IT-WOULD-USE (comes after this one)
- TCK-20261228-ONE-WALKING-CLOCK-FOR-KIND-GROUND-LOAD-AND-WOUNDS and the common action record: until eating and work are off the readiness bar every pace is 1.0

## Related Docs
docs/plans/systemic_world/character_building_design.md; docs/mechanics/02_combat_laws.md; docs/core/attributes_and_classes.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261229-MAGIC/

## Related Code Areas
data/content/entities/ (combat, stat and skill profiles, archetypes); data/content/progression/skills.yaml; src/content/schema.py; src/engine/blow_numbers.py; src/engine/blow_choice.py; src/engine/combat.py; src/progression/leveling.py; src/domains/combat_engagement/power.py

## Assumptions / Open Questions
- None open. The owner answered the weapon question on 2026-12-29 (#1093 8190377175).

## Durable state, lifecycle and clocks
Nothing new is stored. A body restored from a save without an own reach gets its reach from the row, as in the ticket before; a save that already has one keeps it until the next change of level, gear or wounds.

## Problem
Magic users exist in name only. Their attack is named in data ("arcane bolt", "dragon fire") and no fight reads it, so a mage pokes with a staff and a shaman hits like a farmer.

## Approach
Rows for the rule that is there, a magic value per stat profile, and a list of skills an archetype starts with.

## Revert Path
Revert the pull request. Nothing stored changes; mages go back to the staff.

## Implementation Notes
Run 1 (plan steps 2 to 4): `own_magic` was already a stat profile field, so only values moved (new `full_mage_base`, spirit 12, dragon 22). Eight special rows at pace 1.0, staff blow reach 1, Fireball reach 4, new archetype field `starting_skills` with its load check (trait and wits).
Open, for rpg-planner: (1) apprentice and shaman do not put on their staff by choice, since fists (attack 14) score higher than spark or water jet; (2) the apprentice's spark starts out of reach of the wolf but lands when it is beside him (a swing takes time); (3) the strong hero in the Fireball scene now slashes (16) and never casts (15); (4) dragon fire at pace 1.0 is stronger per time than the table's 26.
Run 2 (rulings of rpg-planner): the mage profiles' physical attack is 8, so a magic user puts its staff on by itself (the gear rule is unchanged); dragon fire's strength is 1.35 at pace 1.0; a newborn takes its kind's skills only; the estimate of strength reads the normal attack (`fighting_power`: attack of its sort over pace, and the defence against the other's sort when it is perceived); the checked-in compile contexts name `cold_touch`. The unread `skill_profile` family stays; its removal is filed by itself.

## For The PR Body
- Watch: magic users cast from a distance and guards slash. Wrong if: a magic user with its staff strikes physically, or a body with no special attack changed its reach, damage or rhythm (a staff in the hand aside).
- SimQ coverage: the fight marks already name the normal attack of a blow; no new logic that SimQ cannot see.
- Older tests whose expectation moved: the Fireball range pin and the own magic pins (new values); the hero tests (they name slash); the wounded archer scene (the shaman is out: bare it no longer reaches 3); the staff scene (bare hands reach 1, the staff gives the special attack's reach); the Fireball-against-armour scene (its strong control has no slash, which would beat the fireball); the ordinary blow row test and special attack rows (dragon strength 1.35).
- The staff as a club touches, among shipped archetypes with a staff in their kit, the town healer; any body without a staff special holding a staff goes from reach 3 to 1.
- Bodies whose ordinary attack changed: apprentice mage, arcane mage, moon cult sorcerer, forest druid, lizardfolk shaman, spirit guardian, dragon cult champion, frontier guard, adventurer hero, town hero.

- An apprentice, a shaman and a druid who find a fire axe take it instead of their staff and then strike with it (shown by the table of ordinary blows; the gear choice is unchanged).
- Creatures that appear during play from lairs, as bosses or calamities carry no archetype and so strike with the basic attack.
- Area and splash blows stay physical.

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
Eight callings strike with an attack of their own while they hold the right weapon: mages, druids, shamans and spirits with magic, guards and heroes with a slash. The estimate of a foe reads the same attack. Divergence 2.366. Seen in whole worlds: 491 slashes and 16 sparks by apprentices; nobody with a magic attack of its own struck with the staff as a club.
