---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261229-KINDS-STRIKE-IN-THEIR-OWN-WAY
phase: inprogress
date: 2026-12-29
tags: []
---

# TCK-20261229-KINDS-STRIKE-IN-THEIR-OWN-WAY

## Title
Kinds strike in their own way: wolves bite, orcs strike heavily, spirits burst

## Status
INPROGRESS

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
agent-working/stored_artifacts/TCK-20261229-KINDS-STRIKE-IN-THEIR-OWN-WAY/ (investigation, plan, test plan; written before the work by rpg-designer)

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
- [ ] PR body lines and the daily batch: with the PR.

## Test Summary

q1544 on 988ad12e9c (unit content, progression, combat, tactical, engine, world, entities, tools and architecture; mypy on the changed `src` files): 9190 passed, 3 skipped, mypy clean. Code health 0 new and 0 worse, import contracts 17 kept.

q1545 on 988ad12e9c (all scenes): 1172 passed, 8 failed, 3 xfailed, 1 xpassed. The job printed only the end of its log, so the causes below, except the weapon scene's, are read from the test sources and not from their assertions.
- Weapon scene, 3 rows: the shipped attack row where the test row was expected. Mended in 5fd8edc2f4, not run since.
- Fight scene, spirit row: this ticket's. Cause not known.
- `test_conflict04_fighter_holds_between_blows`, 2 tests: likely the kinds' strikes (the fighter is an orc warchief and the rows expect `ATTACK`; the swing spy watches plain attacks only). Not mended.
- `test_a_founder_mage_learns_fireball_and_a_farmer_does_not`: likely the swing (a staged kill); humans offer no skill. Not mended.
- `test_the_event_file_names_the_attacker`: swing or the orc's strike, not known. Not mended.

q1551 on 472233b725 (the five mended or open scene files and the two other scenes that name a strike): 33 passed.

## Files Changed

Run 1: `data/content/{foundation/traits, living/species, progression/skills}.yaml`; `src/content/{schema, skill_checks, skills}.py`, `core/builder.py`, `engine/evolution.py` and the places that make a body.

Run 2: docs `mechanics/{01_entity_anatomy, 02_combat_laws}.md`, `guidelines/intentional_divergences.md`; tests `mechanic_scenarios/test_a_wolf_and_an_orc_strike_in_their_own_way.py`, `unit/combat/test_natural_strikes.py`, `unit/tactical/{test_surv07_hunt_project_grid, test_no_strike_on_sight_and_the_lethal_blow}.py`.

## Completion Summary
