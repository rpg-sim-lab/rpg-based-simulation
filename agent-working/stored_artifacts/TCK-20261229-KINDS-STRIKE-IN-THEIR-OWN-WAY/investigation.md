---
status: historical
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20261229-KINDS-STRIKE-IN-THEIR-OWN-WAY
artifact_type: investigation
date: 2026-12-29
tags: []
---

# Investigation

Read on main 380d9b03a3 and the skills-into-data branch (b5c0417781). Nothing was run. The full reading is in the investigation of `TCK-20261227-SKILLS-BY-NATURE-AND-NEED`; here is what this change rests on.

## Where a living body is made

There is no common point that may read content: `V2EntityBuilder.build` lies in core. Five places cover every production path; each already reads content to start the body's life.

| Place | Bodies |
|---|---|
| `with_declared_content` (`src/worldbuilding/founder_content.py`) | founders of a compiled world |
| `ArchetypeEntityFactory.build_entity` | catalog spawns, the risen, campaign episode 0 |
| `ArchetypeEntityFactory.build_newborn` | births |
| `_spawn_legacy_guard` (`src/worldassembly/entity_spawner.py`) | the old guard spawn |
| `species_builder` (`src/entities/checked_builder.py`) | camps, bosses, calamities, campaign heroes, campaign survivors |

A survivor is started by `species_builder`, and then its saved skills replace the set.

## Traits

- No kind has `strong_jaws` or `heavy_arms` yet; both are new rows of `foundation/traits.yaml`.
- The body model is too coarse for them: lizardfolk share theirs with humans, orcs with trolls, the undead with spirits. So the two traits go on the species.
- The undead share the body model of spirits, and with it the trait `spiritual`. Harmless while only spirits are offered Arcane Burst; an offer by level or scroll would reach them too.

## Damage, by the shared formula, on defence 4

| Kind | Attack | Plain | Strike | With the strike once in six blows |
|---|---|---|---|---|
| Wolf, Bite 1.5 | 12 | 6 | 12 | +17% |
| Orc, Heavy Strike 2.0 | 18 | 12 | 28 | +22% |
| Orc that also learned Power Strike 1.5 | 18 | 12 | 28 and 20 | +33% |

Lizardfolk and spirits have medium wits too, so they also reach two strikes.

## Weapons

`combat.atk` holds the worn weapon's bonus. A lizardfolk with a sword bites with the sword's attack times 1.5, and the bite wears the sword. The kind's own attack is counted once, so the owner's rule holds.
