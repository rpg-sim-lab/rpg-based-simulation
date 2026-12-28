---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261229-EACH-KIND-GROWS-AT-ITS-OWN-PACE
artifact_type: plan
date: 2026-12-29
tags: []
---

# Plan

A kind says how many points a level is worth. Cut out of `TCK-20261228-BIRTH-TALENT-AND-POINTS-A-LEVEL-PER-KIND`, which adds the talent of one body on top; this goes first and stands alone.

## Shape

- **One field on the species row:** `points_a_level`, optional. Missing means what everybody gets: the sum of `attribute_gain_per_level` (12 today). So the general number keeps one home and is still tuned there.
- **One function:** `level_points(species, settings)` in `src/engine/level_up_choice.py`, the points of one level for a body of that kind.
- **Where it lands:** the points of the attributes that are not open to choice stay as written (endurance 2). The open ones get `level_points` less those. The body places them as before.
- The event needs no new field: its points already say what was placed.
- As built: there was no load check of the wits words against the kinds, so the refusal below is `check_points_a_level` in `check_species_declarations`; its error class and the record id moved to `settings_schema.py` to avoid an import cycle.

| Kind | Points a level | Why |
|---|---|---|
| Goblin, wolf | 11 | many and quick to breed |
| Elf, orc | 13 | |
| Troll | 15 | few, slow, huge |
| Dragonkin | 20 | rare and feared |
| Human, dwarf, spider, undead, lizardfolk, slime, spirit, small plant eater | not written, 12 | the measure of the others; the comment in the file says so |

**Refused at load:** a kind whose number leaves nothing to place (not above the fixed part). Put the check where the word list of the wits is checked against the kinds.

## Steps

1. The scene and the table, red.
2. The field, the check, the six rows with one comment.
3. `level_points` and its one use.
4. Chapter 01 "Level Up Rewards" and the progression contract: one sentence and the table; the content usage text of the field.

## Design correction

In the design (v6, "Kinds grow at their own pace") replace "troll 15, a later dragon 20" with "troll 15, dragonkin 20".

Reason: the catalogue has no dragon, and the dragonkin is its dragon kind: winged, large, fire in its blood, its one archetype a boss. With "a later dragon" the number would wait for a kind nobody has planned, and the most feared kind of today would grow like a human. If a true dragon comes, it gets its own number. rpg-planner names this to the owner in the merge ask; if he says no, the dragonkin's line goes and it has 12.

## Not in this change

The talent of one body. Other starting values per kind. More experience for a kind.

## Hazards

- Build on the finished level-up change; the same function was just rewritten.
- `LevelGrowth.points` is totalled over several levels gained at once: multiply the points of a level, not the total.
- The catalog fingerprint moves; so do hashes of every run in which one of the six kinds gains a level.

## What moves

From level 2 on: goblins and wolves grow a little slower, orcs, elves, trolls faster, dragonkin much faster. Over ten levels a goblin has 9 points fewer than a human, a troll 27 more. Fights between them shift with level; listed, not tuned.

## Shared mechanism

None new.

## Revert

Revert the pull request. Points already placed stay.
