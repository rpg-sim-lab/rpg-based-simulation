---
status: active
layer: strategy
authority: P2
audience: agent
artifact_type: plan
ticket_id: TCK-20261227-A-BODY-CHOOSES-WHERE-ITS-LEVEL-UP-POINTS-GO
date: 2026-12-28
tags: [cognition]
---

# Plan: a body chooses where its level-up points go

The rule, its numbers and its limits are in investigation.md (rpg-designer). This plan says how it is built. Read on main 7b9e9965e.

## Shape
One choice function with a list of reasons. A reason is a named signal of the body, worked out in code; how far it pushes which attribute is a data row. A later reason (an aim, practice) is one more signal and one more row; a later attribute is one more column. No attribute, role or kind name stands in the code.

## Steps
1. **Data**, `progression_settings.yaml`: `level_up_bravery_weight` is replaced by one block `level_up_choice`:
   - `open_attributes`: [strength, vitality], in the order that breaks a tie. An attribute of `attribute_gain_per_level` that is not listed keeps its written gain; the gains of the open ones are the points to place, and each open one's gain is its base weight.
   - `push`: per reason, how far it moves each open attribute at full strength: temperament {strength 0.6, vitality -0.6}, fights {0.3, -0.3}, wounds {-0.3, 0.3}.
   - `taste` 0.5 and `chance` 0.15: the most either way, for each attribute by itself.
   - `kind_push`: tendency word to number: low -0.2, low_medium -0.1, medium 0, medium_high 0.1, high 0.2, very_high 0.3.
   - `wits`: small, medium, large, each with kind, temperament, taste, fights, wounds, chance, as the table in investigation.md. A kind without declared wits counts as small.
   - `least_weight` 0.2, `height_ratio` 3, `fights_full_at` 3, `wounds_full_at` 3, `least_reason` 0.1.
   The schema version goes up. The schema is strict: all keys required; open attributes are keys of the gains; push rows cover exactly the open attributes; the wits rows are the three bands with all six columns; each number in its range. The loader gives the same as read-only records. A check that every species' word for an OPEN attribute is in `kind_push` is a test over the real catalog, not code.
   `attributes.yaml` gets a `vitality` entry. No species gets a vitality row.
2. **Choice**, `src/engine/level_up_choice.py`: `choose_level_up_growth(entity, settings, world_seed, levels_gained) -> LevelGrowth`, read-only.
   - Signals: temperament = 2 x bravery - 1. Fights = (easy wins - near deaths, flights and losses) / max(`fights_full_at`, all of these), over the outcomes in the body's own combat memory. Wounds = min(1, unhealed wounds / `wounds_full_at`).
   - Each level by itself, `new_level` from the present level up: weight = base x max(`least_weight`, 1 + sum of pushes + chance) x min(1, `height_ratio` x average of the other open attributes / its own). "Its own" is the attribute now plus the points placed so far times aptitude, whole numbers. With one open attribute the height part is 1.
   - Points one by one to the largest weight / (points got this level + 0.5); a tie goes to the first in the data's order. Same arithmetic order as the paper script, so that the control holds bit for bit.
   - Draws: `DeterministicRNG(world_seed)` in a NEW stream `Domain.PROGRESSION` (12, appended), so no other draw moves. Taste: tick 0, body id, sub id = the attribute's fixed number. Chance: tick = the new level, sub id = 100 + that number. The fixed number is the attribute's place in the attribute component, which only grows at its end. Both spread evenly from -1 to 1.
3. **What it returns.** `LevelGrowth` now holds the TOTAL of all levels gained, before aptitude, with bravery and `reasons`: at most two typed `GrowthReason(reason, attribute)`. `chose` goes: every body chooses now and nothing else reads it. A reason counts by how much more it pushes the attribute that got most points than the others on average; it must be at least `least_reason`; the strongest two; none: ("kind", that attribute). Equal points: the reason names the attribute it pushes most. Chance is never named.
4. **Caller**, `src/engine/evolution.py`: passes `state.seed` and the levels gained, and adds int(total x aptitude). Endurance and any other closed attribute: written gain x levels, as today. Nothing else there changes; skills by level stay as they are.
5. **Event**: `level_up` carries strength, vitality, endurance (totals), bravery and `reasons` as a list of {reason, attribute}. The rollback extractor stays. No new event type, no stored field.
6. **Tests** as in test_plan.md, written first; the control against today's formula is written and green BEFORE the old function is replaced.
7. **Docs**: chapter 01 "Level Up Rewards", the attribute progression contract, the event ledger line if it lists the payload, the mechanism registry line of the choice, one divergence entry 2.326 (Intentional Gameplay Change, owner #1093 8119554379) that names the scene and amends the bravery split.

## Scope guards
- No change to aptitude, the cap, the XP curve, the totals, skills by level, the team role rule or saved bodies' `unspent_ap`.
- No new record of a life, no agility, no talent per kind (its own ticket).
- A test that states the old exact split keeps its meaning by running with taste, chance, kind, fights and wounds at 0. Any other red test: stop and report.

## Known results, not defects
More bodies become one-sided, so the front fighter or protector role settles earlier. An old wound pushes for as long as it is recorded unhealed; healing wounds is a later milestone.
