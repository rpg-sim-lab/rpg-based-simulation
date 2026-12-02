---
status: active
layer: world
authority: P2
audience: agent
ticket_id: TCK-20261201-M1-PLACES-SLICE-0-SPECIES-HOME-RANGE-AND-A-HOME-POSITION-AT-PLACEMENT
artifact_type: investigation
tags: []
---

# Investigation

Written by rpg-implementer, 2026-12-01, AFTER the first code draft and BEFORE any run (the dispatch asked for artifacts before code; the draft was written first, nothing has been executed). All INSPECTED on origin/main bb1e4a661; cites the item 4 plan 1404b409b (investigation 2.7 and 2.8).

## Readers of home_position (every one needs leash_radius > 0)
src/engine/rpg_depth.py LeashService: is_beyond_leash (:190), in_home_area (:200), way_in_range (:211), should_give_up_chase (:222) each return the leash-less answer when `leash_radius <= 0`; get_return_home_target (:237) returns the home but its only caller is tactical_hold.py:76, after a leash-gated test (:74); is_at_home has no caller. Callers: tactical.py:288 (leash_return_update), candidate_selector.py:213 (in_home_area), way_in_range users (work_shift.py:67, scorers.py:99, opening_steps.py:71, :140, :149, :184), opening_steps.py:97 (leash > 0 test of its own), camp_food.py (way_in_range). apply.py:742 copies the field. So a home position with leash 0 is read by no decision (INSPECTED); the silent-ness test pins it by the readers' own answers.

## Build paths (what is set, what is not)
- Classic compiler (the gate worlds' path), compiler.py:781: wrote only `region_id`. Now also `home_position` = the placement tile (x, y), for a species whose home_range is not none (looked up through the warmed catalog by `species_kind`, as the monster-breeder refusal does). A compile with no content context uses the role label as kind: it keeps none.
- Archetype-native spawn, `ArchetypeEntityFactory.build_entity` (WorldEntitySpawner, and `build_risen` which calls it): wrote no navigation. Now home_position = spawn.position for a kind with a range; risen undead keep none. The spawner's legacy-guard branch (`_spawn_legacy_guard`, no archetype_id) is NOT given one: it builds from a profile (campaign path), left out and stated.
- `build_newborn`: no change; `_COPY_MOTHER_ANCHORS` is False, so a newborn has no home_position (held between the leads).
- generator.py spawn_* (three paths, leash 10, 10, 8): already write home + leash from `pos`; untouched (R1 retires the hardcoded leash).
- survivor_rebuild, life_stage: not touched.

## What the plan missed
1. `navigation.home_position` is ALREADY in the canonical form (`to_canonical_dict` emits it always, None today): so the state hash and every checkpoint/digest moves ONLY for bodies that now carry a value, by that one field; no new canonical key, but a canonical/digest pin that contains a homed body moves (an owner ask per file). The catalog fingerprint also moves (species.yaml is a hashed family).
2. A second placement path exists beyond the compiler and the generator: `ArchetypeEntityFactory.build_entity` (spawner and risen), which writes no navigation today.
3. `kind_property_gap_issues` (CAT-PROP-001) is the existing check for a declared band; home_range joins it as a WARNING-level gap like power and wits.
4. Divergence numbering: 2.255 is taken by the zero-hp branch; slice 0 uses 2.258 (2.255 zero-hp, 2.256 heals and 2.257 the ENTITY_ACT strip are taken on main).
5. Per-species values past the kernel spec's generic four are mine (troll, slime, spirit, undead, lizardfolk; dragonkin is small by the owner's item 7 D answer, #1045 7332882672): designer to confirm.

## Not run
Nothing executed: no pytest, no state-hash comparison.
