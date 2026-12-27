---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261227-A-PLACED-BODY-CARRIES-ITS-ARCHETYPES-NEED-AND-DRIVE-PROFILE
phase: done
date: 2026-12-27
tags: [simulation-quality]
---

# TCK-20261227-A-PLACED-BODY-CARRIES-ITS-ARCHETYPES-NEED-AND-DRIVE-PROFILE

## Title
A placed body carries its archetype's need and drive profile ids

## Status
DONE

## Tier
standard

## Type
repair

## Priority
P1

## Route
R3

## Estimate
files 20; src small; layers 2

## Request Summary
Slice 1 of TCK-20261007-COMPILED-ENTITIES-GET-DEFAULT-NEED-AND-DRIVE-PROFILES-WITH-VISIBLE-PROVENANCE (the parent, which stays open). rpg-designer ruled on 2026-12-26 that caution reaches every placed body.

## Scope
- The classic compile writes `need_profile_id` and `drive_profile_id` of the body's row.
- A label-only population (hero, merchant, scout) gets the same two ids on both build paths, and nothing else of the row.
- `disciplined_protector` safety goes from medium to low.
- The unread pressure set and the tie distance factor built on it are removed.

## Out of Scope
Boss, lair and calamity bodies (TCK-20261226-LIVE-SPAWN-PATHS-STAMP-AN-ARCHETYPE-ID), default profiles with visible provenance (the parent), curiosity rows (a later content PR), tuning.

## Acceptance Criteria
- [x] Every placed body with an archetype carries both ids; a label-only one takes nothing else from the row.
- [x] A placed body struck by an equal leaves a fight it chose sooner than the same body without the ids (real kernel, two kinds, with the control).

## Related Tickets
- TCK-20261007-COMPILED-ENTITIES-GET-DEFAULT-NEED-AND-DRIVE-PROFILES-WITH-VISIBLE-PROVENANCE (parent)
- TCK-20261226-RECIPES-NAME-AN-ARCHETYPE-SO-HEROES-AND-MERCHANTS-CARRY-ONE

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/simulation/domains/motivation_contract.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261227-A-PLACED-BODY-CARRIES-ITS-ARCHETYPES-NEED-AND-DRIVE-PROFILE/plan.md

## Related Code Areas
`src/worldbuilding/compiler.py`, `src/worldassembly/resolver.py`, `src/worldassembly/entity_spawner.py`, `src/engine/tactical.py`, `src/world/motivation/pressure_resolver.py`, `data/content/living/drive_profiles.yaml`

## Assumptions / Open Questions
35 humans of the hand-written populations have no archetype and still carry no ids.

## Durable state, lifecycle and clocks
No new field. Two existing identity properties, written once when the body is built. An old save without them reads 0 caution, as before.

## Problem
Born and spawned bodies carry their row's profile ids; placed bodies carried none, so their drive-based caution read 0.
N/A: a write that was missing, so no single line holds the fault.

## Approach
Each build path writes the two ids of the row it already names. No default and no computation.

## Behaviour: caution by kind
Caution is the average of the need profile's and the drive profile's safety (computed from the data files, not measured). Every placed body read 0 before.

| kind (placed) | before | after |
|---|---|---|
| heroes (town_hero) | 0 | 0.60 |
| travelling merchants | 0 | 0.90 |
| bandit scouts, goblins, orc brutes, swamp troll, lizardfolk scouts | 0 | 0.75 |
| guards, rangers, druids, dwarven hunters, orc warchief, wolves, spiders, spirits, dragon cult | 0 | 0.60 |
| workers, smiths, healers, mages, lizardfolk shamans, small plant eaters | 0 | 0.90 |
| undead | 0 | 0.30 |

The largest change is 0 to 0.90 (merchants, workers, smiths, healers, mages, plant eaters). Born and spawned protectors, which already carried the ids, go from 0.75 to 0.60.

Watch / Wrong if: merchants that never leave town; heroes that flee from fights they used to win.

## Revert Path
Revert the PR's commits; there is no off switch.

## Implementation Notes
The plan moved here from the parent. The branch was built on the own-land branch; after main took that in squashed, files this slice never changed were taken from main.
- The committed compile_context.json of the 14 labelled worlds were regenerated: 35 bodies gain need_profile_id and drive_profile_id (need humanoid_survival 35; drive disciplined_protector 30, profit_seeker 4, opportunistic_raider 1); no other body data moved. Fingerprints and manifest ids follow. dungeon_crawl and swamp_border_world lose one catalog warning each (CAT-DEAD-001, "Archetype 'town_hero' is active but never consumed"): a label-only population now reads that row.

## Test Summary
- Full run on 712d65a42: 18453 collected. Unit 15648 passed, 13 skipped, 2 failed; mechanic scenarios 838 passed, 5 xfailed, 1 failed; integration (without extra_slow) 1485 passed, 7 skipped, 3 xfailed; integrity 31 passed; architecture 409 passed; mypy gate and code health rc 0; import contracts 1 stale ignore.
- The three failures were the label-only hero scene (its world placed no town_hero; now hero_guild_routing) and row 1 of the no-strike-on-sight rows in two cases (STRIKE 23.2 -> 15.98: the merchant's own caution, 0.80 -> 1.16). The stale import ignore is removed.
- Recheck on 647ab5b9c (the scene, the tactical file, the two tool-user test files, tests/simulation_quality): 704 passed, 85 skipped, 1 failed. The failure is the extra_slow birth test (seed 42, no two-parent birth in 3000 ticks); not run on the base. rpg-planner reports main 64421f78f with the load governor pinned also gives 0 births on that seed (TCK-20261227-THE-BIRTH-TEST-WAITS-FOR-A-BIRTH-BY-CHANCE).

## Files Changed
- src: `worldbuilding/compiler.py`, `worldbuilding/recipe.py`, `worldassembly/{resolver,entity_spawner,models}.py`, `engine/tactical.py`, `world/motivation/pressure_resolver.py`, `world/perception/gate.py`
- data: `content/living/drive_profiles.yaml`; the resolved snapshots of 14 worlds (compile_context, assembly_report, provenance_manifest; validation_report in two)
- docs: mechanics chapter 04, the cognition, motivation, memory and opportunity-provider contracts
- tests: two new files, label-only recipes and pressure consumers updated, the pressure resolver's unit tests of the removed set deleted

## Completion Summary
Placed bodies with an archetype carry its need and drive profile ids, so their caution is read from their profile; guards' safety trait is low instead of medium. Not measured: how many fights this ends early in a full world. Left open: 35 hand-written humans without an archetype; live spawn paths and default profiles stay with the parent ticket.
