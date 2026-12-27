---
status: active
layer: simulation
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261007-COMPILED-ENTITIES-GET-DEFAULT-NEED-AND-DRIVE-PROFILES-WITH-VISIBLE-PROVENANCE
date: 2026-12-26
tags: [simulation-quality]
---

# plan: slice 1, a placed body carries its archetype's need and drive profile ids

Ruling: rpg-designer 2026-12-26, "caution reaches every placed body". Waits for the three archetype PRs (the third stamps an archetype on boss, lair and calamity bodies), #1405 and the renewal PR; its own daily run.

## Rule
Every body built from a row writes `need_profile_id` and `drive_profile_id` as resolved for that row, as the factory already does for born and spawned bodies. Explicit only: no default, no computation, no new field, no provenance field in this slice.

## Writers
1. Classic compile (`worldbuilding/compiler.py` `_population_properties_and_species`): from the compile context profile, next to `archetype_id`.
2. Label-only recipes (hero, merchant, scout): resolution puts the two ids of the named row on the profile, and both build paths write them. Nothing else from the row: no gear, stats, gold or faction.
3. Boss, lair and calamity bodies (generator): no row is chosen here. The third archetype PR stamps their archetype; this PR only reads that row's two ids, as for every other body.

## Effect (the ruling's section 3)
- Caution base stays; `disciplined_protector` safety medium -> low in the same PR: guard, ranger, druid, dwarven hunter, hero, orc warchief 0.60; goblins and orc brute 0.75; commoners 0.90; spiders and wolves 0.60; undead 0.30.
- Fleeing from an equal: 2 to 3 hits before it turns -> mostly 3.
- Choosing a fight one band up: from bravery 0.67 today -> 0.86 (0.60), 0.91 (0.75), 0.94 (0.90).
- THE LARGE ONE: in a fight it chose, struck by an equal, a body stands from bravery 0.61 today -> 0.92 (0.60), 0.99 (0.75), never (0.90). More fights break off after the first blow, and "they wound but do not finish" gets worse at first.
- No hunger or sleep rate moves: the row's need is the species' need. State hash pins move.
The PR reads by kind: fights broken off after the first blow, kills by people, deaths in flight.

## Readers
Only `pressure_resolver.caution_safety` (decide) changes. `need_rates`, the need counts and `own_land.territory_drive` read the same profile as before. `resolve_pressures` feeds only `pressure_dist_mod` in `tactical.py`, one positive factor per body that reorders nothing: removed in its own commit.

## Not covered yet
35 humans have no archetype (the hand-written populations `pop_0`, `pop_1`, `pop_2` in eleven worlds and `trading_pop_0` in four). The test "a living body with neither id fails" goes in only when none is left.

## Tests
- Real kernel, two kinds: a placed and a born body of one kind decide alike (final result); control with the id removed.
- Placed and born wolf: equal caution. Placed guard 0.60, goblin scout 0.75, worker 0.90.
- Every living body in the shipped worlds above 0, the 35 named above excepted by name until they carry an archetype.
- A label-only hero carries both ids and no gear, stats, gold or faction from the row.
- The five loader checks pass.
- An old save without the ids: `own_land`'s archetype fallback stays; the ticket names when it goes.

## Also
The chapter 04 limit line "its drive-based caution does not" goes. Ticket text: slice 1 done, the rest of its scope stays.

## Commits
1. Data: protector safety low.
2. Writers and tests.
3. `pressure_dist_mod` removal.
4. Docs.

## Changes after main moved (rpg-planner, 2026-12-26)
- Stacked on the goblin/orc rows branch; #1412 is taken in once merged; the PR opens after both.
- Writer 3 (boss, lair, calamity bodies) is out of this PR: it follows TCK-20261226-LIVE-SPAWN-PATHS-STAMP-AN-ARCHETYPE-ID.
- This is PR A: protector safety low, the id writers, the `pressure_dist_mod` removal.
- PR B (content only, after PR A and after #1424): adventurer_hero's own profile (protector values with safety low, duty medium, curiosity high, wealth medium); curiosity medium for raiders and ritual_fixated, low for disciplined_protector and warband_leader. Scene: two kinds, one a raider, with a control; a raider that walks into town and starts a fight is reported first. Its plan lists every reader of wealth and duty in one line each.
