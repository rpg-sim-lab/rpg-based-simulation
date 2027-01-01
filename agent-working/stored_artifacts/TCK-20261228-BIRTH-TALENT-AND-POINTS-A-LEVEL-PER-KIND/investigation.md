---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261228-BIRTH-TALENT-AND-POINTS-A-LEVEL-PER-KIND
artifact_type: investigation
date: 2026-12-29
tags: []
---

# Investigation

Read on main 380d9b03a3 and on the level-up branch (814d298fbe). Nothing was run.

## The birth gift record of today

`GeneticProfile`: six multipliers (strength, agility, intelligence, wisdom, constitution, charisma), 0.8 to 1.3.

- It stands on the lifecycle component (`genetic_profile`, none by default) and, as a copy of the father's, on the pregnancy (`father_genetic_profile`).
- Only births write it. Founders, spawned bodies, the risen and campaign survivors have none; a birth makes one up for such a parent.
- **No behaviour reads any of it.** `apply_genetic_profile` has only tests as callers. `LifecycleUpdate.genetic_profile_set` has no emitter.
- Children of one litter get exactly the same profile: the number of the child is not in the seed. For a talent it must be.
- `AptitudeComponent` is another thing: eleven factors, all 1.0, of which the level-up reads the nine named after attributes. Left alone.
- The file also holds a second, unused skill calculation (`SkillScalingSystem`, `SkillDefinition`, `SkillType`). Only tests use it. Left alone; report it.

## Where a body is made

The same makers that draw a personality from the world's seed and the body's number:

| Maker | Has the world's seed as |
|---|---|
| the compiler, for founders | `seed` |
| `ArchetypeEntityFactory.build_entity` (also the risen) | `seed` |
| `ArchetypeEntityFactory.build_newborn` | `birth.seed` |
| `_spawn_legacy_guard` | `seed` |
| four spawners of `EntityGenerator` | `self.world_seed` |
| the campaign runner's heroes | `spec.seed` |
| campaign survivors | the carried record |

There is a pattern for a step after the build: `with_home_given`, `with_known_places`.

## Randomness

- `DeterministicRNG.get_float(domain, tick, body, sub_id)` mixes by XOR. Small sub ids would let neighbouring world seeds swap draws; the level-up choice therefore keeps its sub ids 256 apart and uses 256 to 2,305 in `Domain.PROGRESSION` at tick 0.
- The father may be dead at birth; his copy on the pregnancy is why he still counts.

## Saves

- The hash includes the lifecycle component, so every hash moves once.
- A checkpoint is a pickle with a list of field names per class, checked before loading. A removed field refuses the file. A field that **takes the place** of another is accepted with a `FieldRule` that has `replaces` and `upgrade` (precedent: `refusals` for `refused_tick`). A class that is gone also refuses the file: `GeneticProfile` must stay readable.
- A campaign's `EntityCarryForward` has no birth field; it needs one, or a survivor loses its talent between episodes.

## Who shows it

- `body_facts` writes the body row of the review record: `id, kind, occupation, max_hp, birth_tick, parents`. A new key is allowed there without a new schema number.
- `birth_payload` is the one shape of `demographic_birth`, used by both event paths.
- The review page lists a chosen body's facts in `ReviewApp.tsx`; `record.ts` keeps only the kind from the body row.

## The paper

`talent_family.py` (design v6): a parent hands on at most "excellent"; the child gets that or one rank less, half and half. With these rules the ranks settle at 17, 38, 33, 11 and 0.5 in 100.
