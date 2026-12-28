---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261227-A-KINDS-MIND-COMES-FROM-ITS-SPECIES-DATA
artifact_type: investigation
tags: [cognition]
date: 2026-12-27
---

# Investigation: a kind's mind comes from its species data

Read at commit a702cf33b (main plus quests PR 2). Files read only; nothing was run. "Inferred" marks what was not read directly.

## The limits do not follow the attributes in play
The capacity formula (`src/strategy/cognition_capacity.py:15`) has no live caller: `intelligence.py:1488-1492` wraps it and nothing in `src` calls that. Every built body keeps the default `CognitionProfile` (`src/core/strategic.py:809-824`): 3 places, 8 leads, 5 concerns, breadth 3, depth 2, resistance 0.3. So setting the three attributes changes no limit. This is `TCK-20261027-HUNGER-CAPACITY-DERIVATION-HAS-NO-LIVE-CALLER` (open, P1). Its Part 2, "wire it or change the Bible", is reserved for rpg-planner, waits for Part 1's count, and its two blocking tickets are done. The ticket's "today's two places" is what the formula gives for a mind of 5, not what a body has.

## Where bodies are built
No path sets the three attributes from content; all default to 5 (`src/core/state.py:573-576`).

| Path | Site |
|---|---|
| Compile | `src/worldbuilding/compiler.py:793-820`, through `with_declared_content` (`src/worldbuilding/founder_content.py:23`) |
| Spawn, risen | `ArchetypeEntityFactory.build_entity` (`src/entities/archetype_factory.py:160`); `build_risen` (:191) calls it |
| Birth | `build_newborn` (:220) |
| Spawn with no archetype | `src/worldassembly/entity_spawner.py:145` |
| Mid-run spawns, campaign survivor, scenario runner | `species_builder` (`src/entities/checked_builder.py:17`) |
| World boss | `src/world/calamity.py:76` through the generator; `world_boss` has no species row, so it keeps 5 |
| Compile with no content | `kind` is a role label, no species row: keeps 5 |

`V2EntityBuilder` itself is deliberately not hooked (`checked_builder.py` docstring), and `core` cannot import content. So: one helper, called at these five sites, and a source scan like `tests/unit/world/test_v2entitybuilder_sites_check_senses.py` so a new site cannot forget it. The survivor calls `.attributes(...)` after `species_builder` and skips missing values, so a carried mind wins. Attributes must be set before `build()`.

## What reads the three attributes
| Reader | Effect of a change |
|---|---|
| Skill damage, `src/engine/rpg_depth.py:342-357` | Magical: +0.9 x INT x power. Only `fireball` (power 2) is not physical (`src/core/skills.py`). Learned at level 10 by the hero role (`progression_settings.yaml:53`, `evolution.py:108-112`) |
| Opponent estimate, `combat_engagement/perception.py:70-84`, `power.py:89-99` | PER on a scale of 99, so 5 to 10 is a small gain in certainty; under 4 adds the note `poor_perception`, which nothing reads |
| Curiosity in adventure scoring, `src/domains/adventure/scoring.py:140-147` | INT / 10, **with two traps**: above 10 it falls to about 0.01, and at 1 it reads 1.0. Used for the ask and scout routes; `ENABLE_ADVENTURE_ROUTING` defaults to OFF |
| Elder bonus, `src/domains/demographics/cohort.py:74,87` | int(WIS x 0.3) once |
| Campaign carry-over, attribute-change events, checkpoint and state hash | Carried or recorded as they are |

- **Not affected:** HP, attack, defence, evasion (`src/core/derived_stats.py:13-20` reads none of the three), XP and levels, speed.
- **No caller in `src`:** `DiscoveryService.get_discovery_threshold`; genetics multipliers (`apply_genetic_profile`).
- **API:** no route shows a body's attributes (grep of `src/api`); `/attributes` lists the catalogue, so it gains one row.
- `docs/core/attributes_and_classes.md` describes XP, MATK and vision effects of these attributes that the code does not have.

## The words
- `attribute_tendencies` is free text (`src/content/schema.py:268`). Its keys must be ids in `data/content/foundation/attributes.yaml` (`resolver.py:251`), which has no `wisdom` row.
- All 14 species have intelligence and perception. `willpower` is no substitute for wisdom: it means resistance to panic, and slime, troll and lizardfolk lack it.
- `medium_low` and `low_medium` are both used. Goblin and orc are people and have `medium_low` intelligence, so that word must be worth 5.
- `check_species_declarations` (`src/content/repository.py:290`) runs on every `load_all` (:613) and raises typed errors: the place for a missing word.

## Nothing is built twice
- TCK-20261128 (agility): agility and readiness from the same words. Open, not started. This ticket leaves agility alone; that one can add to the same table.
- TCK-20261207-COGNITION-C1 (slice 9): the spread around the mean, aptitudes, traits. This ticket gives the means only.
- `wits` and `intelligence_tier` are other scales with their own readers or none; left alone.
