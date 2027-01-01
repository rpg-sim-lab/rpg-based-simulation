---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261227-SKILLS-BY-NATURE-AND-NEED
artifact_type: investigation
date: 2026-12-29
tags: []
---

# Investigation

Read on main 380d9b03a3, on the skills-into-data branch (b5c0417781) and on the level-up branch (814d298fbe). Nothing was run.

## Where a living body is made

There is no common point that may read content: `V2EntityBuilder.build` lies in core. Five places cover every production path; each already reads content to start the body's life.

| Place | Bodies |
|---|---|
| `with_declared_content` (`src/worldbuilding/founder_content.py`) | founders of a compiled world |
| `ArchetypeEntityFactory.build_entity` | catalog spawns, the risen, campaign episode 0 |
| `ArchetypeEntityFactory.build_newborn` | births |
| `_spawn_legacy_guard` (`src/worldassembly/entity_spawner.py`) | the old guard spawn |
| `species_builder` (`src/entities/checked_builder.py`) | camps, bosses, calamities, campaign heroes, campaign survivors |

- Every body starts with 5 in each attribute. Spawned bosses may start at level 1 to 22 with attributes still at 5.
- A campaign survivor is started by `species_builder`, and then its saved skills replace the set.
- **Founders of a compiled world get no traits of their own** (`identity.traits` is empty); catalog spawns get the archetype's and the species'. So a requirement must read the kind's row, or most worlds have no bite. The gap itself is the first step of `TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR`.

## What a requirement can read

- Kind: `natural_traits`, the body model's `traits`, `wits` (small, medium, large). No kind has `strong_jaws` or `heavy_arms` yet; both are new rows of `foundation/traits.yaml`.
- The body model is too coarse for them: lizardfolk share theirs with humans, orcs with trolls, the undead with spirits. So the two traits go on the species.
- Decision code may not read `natural_traits` (`test_kind_properties.py` lists its two readers); the content layer may.
- Attributes: only strength, vitality and endurance rise with a level. After level 2 an ordinary body has strength 10; the most careful one, which puts nearly all in vitality, about 6.

## How a skill is learned today

- `skill_unlocks` in the progression settings: 2 power_strike, 5 swift_reflexes, 10 fireball. `EvolutionSystem.evaluate` grants the ones of the levels just passed, to `EntityRole.HERO` only (one row in `name_switch_allowlist.yaml`). A level missed is missed for good.
- `skill_unlocked` exists as an event (payload: skill, tick) with a scorer row `skill_growth`. The live shaper reads it from the update, an old path from two states. The level-up reasons were added to the live path only.
- `verify_skill_legality` has no caller and compares the tick a skill is ready with 0. `SkillActions.execute_skill` checks learned, rest and stamina itself, and two tests run it: `tests/mechanic_scenarios/test_act_proposal_effects_once_through_the_real_tick.py`, `tests/integration/pipeline/test_combat_legality_matrix.py`.

## Reachability of every requirement

| Skill | Requires | Meant for | At birth | When learned |
|---|---|---|---|---|
| Bite (next ticket) | strong jaws | wolf, spider, lizardfolk | has it | from the start |
| Heavy Strike (next ticket) | heavy arms | orc, undead | has it | from the start |
| Arcane Burst (next ticket) | spiritual body | spirit | has it | from the start |
| Power Strike | wits medium, strength 8 | people, spirits, dragonkin | 5 | about 10 at level 2; a very careful body at level 3 or 4 |
| Swift Reflexes | wits medium | the same | has it | level 5 |
| Fireball | wits medium (a feeling for magic joins it with the birth traits) | people, spirits, dragonkin | has it | level 10 |

## Who learns something new

Kinds with medium wits: human, goblin, orc, elf, dwarf, lizardfolk, spirit. With large wits: dragonkin. Every one of their bodies, not only heroes, learns Power Strike at about level 2, the better evasion of Swift Reflexes at 5 and Fireball at 10. Wolf, spider, troll, undead, slime and the small plant eater have small wits and learn none.

## Why the check of quest and craft requirements is not used

`src/world/providers/requirements.py` asks the world for gold, items and places. A skill asks only what a body is, from the content layer, with no world at hand.
