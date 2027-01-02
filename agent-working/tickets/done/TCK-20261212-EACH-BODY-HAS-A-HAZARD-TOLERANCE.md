---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261212-EACH-BODY-HAS-A-HAZARD-TOLERANCE
phase: done
date: 2026-12-12
tags: []
---

# TCK-20261212-EACH-BODY-HAS-A-HAZARD-TOLERANCE

## Title
Each body has a hazard tolerance that scales the hazard damage it takes

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P2

## Route
R3

## Estimate
files 10; src 150-400; layers 3

## Request Summary
Split from TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE (rpg-planner, 2026-12-12): that PR carries only the activity period and the sleep fixes. Roadmap §12.3 milestone 1: "hazard tolerance per body". rpg-designer (2026-12-12): it fits as a per-body multiplier in data (0, 0.5 or 1 on hazard damage), without the time-of-day curve, and needs its own small table.

## Scope
1. rpg-designer writes the table: which hazards, which kinds and bodies, the values, and the expected effect on paper.
2. Declare the tolerance in content; one reader where hazard damage is applied, with no kind branch.
3. Whether a body's choice of route weighs its own tolerance: decide in the design.

## Out of Scope
- The activity period and sleep.
- New hazards.

## Acceptance Criteria
- The tolerance is declared in content and read in one place; a test shows two bodies with different tolerances taking different damage in the same hazard.
- Bible, parity and divergence rows in the same change.
- The PR names its SimQ coverage.

## Related Tickets
- TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE
- TCK-20261109-MILESTONE-1-KINDS-BY-PROPERTIES-EPIC

## Related Docs
- docs/plans/systemic_world/m1_kernel_spec_items_2_6.md
- docs/plans/systemic_world/roadmap.md (§12.3)

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261211-SIMQ-COVERAGE-AUDIT-OF-EVERY-CRITICAL-M1-RPG-BEHAVIOUR/investigation.md

## Related Code Areas
- content schemas, hazard damage in src/engine/, src/world/

## Assumptions / Open Questions
- After the day/night PR.

## Durable state, lifecycle and clocks
A content value on the species row, read where the damage is applied. No new lifecycle or clock.

## Problem
Every body takes the same hazard damage, whatever it is made of.

## Approach
Design table, then a data field with one reader.

## Revert Path
Revert the slice PR.

## Implementation Notes

**Homes and generated worlds (planner, 2027-01-01).**
- The worker's home test counts by tile, the plan counted by region name. It found a fourth home: `old_mine` (level 2) lay over the west half of `sacred_grove` and harmed the elf wardens who start there, in both worlds that have a grove. The grove now starts at x 61, where the mine ends. It loses two of its cover patches with the area.
- Generated again with `python -m src.worldbuilding.cli resolve <world>` for dungeon_crawl, generated_frontier_3_42, simq_scale_stress_seed42 and frontier_extended. The worker's own limits refuse this command; the planner runs it.
- Camp spawns are in the home test. Bodies born later start beside a parent and are not checked apart.
- Doc lines that said endurance belongs to a faction, corrected: ch05 "Native Endurance", divergences 2.20 and 2.30, scenario SPC-S13, the evidence of ENV-02, ENV-08 and BODY-08.

## Test Summary
- `tests/unit/world/test_hazard_tolerance.py`, `tests/unit/worldassembly/test_home_land.py` and the scene `test_land_takes_by_the_kind_that_stands_on_it.py` (human loses half, goblin nothing, the same land).
- Wide run of the three tickets together on ab01b9ee0 (fast set): mechanic scenes 1,163 passed; units 17,377 passed; integration, simulation quality and refactor 1,426 passed; architecture, arena, regression and the rest 4,310 passed; tests of the tools 9,967 passed.
- What failed there: three compile reports of the worlds that were generated again were out of date (compiled again, green now); five arena tests, the 5k run and the bravery quartile fail with the same figures on main 5612b462e without this change (rpg-planner repairs the arena tests, the other two are listed as known reds); `test_arena_5v5_startup` checks the memory of the whole test process and passes when the arena runs alone; one test of the worker sandbox expects its folder under /tmp, and this run's was elsewhere.
- After the last edits: units of the engine, combat, world generation and tools, the land scenes and the world freshness tests: 6,666 passed, 4 skipped. After the cover search was rewritten: 645 passed.

## Files Changed
- data/content/entities/populations.yaml
- data/content/living/species.yaml
- data/content/social/factions.yaml
- data/content/world/runtime_regions.yaml
- data/content/world_modules/forest_warden_grove.yaml
- data/content/world_modules/moon_cult_ruins.yaml
- data/content/world_modules/scalable_bandit_camp.yaml
- data/worlds/dungeon_crawl/resolved/assembly_report.json
- data/worlds/dungeon_crawl/resolved/provenance_manifest.json
- data/worlds/dungeon_crawl/resolved/validation_report.json
- data/worlds/dungeon_crawl/resolved/world.resolved.yaml
- data/worlds/dungeon_crawl/world_compile_report.json
- data/worlds/frontier_extended/resolved/assembly_report.json
- data/worlds/frontier_extended/resolved/compile_context.json
- data/worlds/frontier_extended/resolved/provenance_manifest.json
- data/worlds/frontier_extended/resolved/validation_report.json
- data/worlds/frontier_extended/resolved/world.resolved.yaml
- data/worlds/frontier_extended/world_compile_report.json
- data/worlds/generated_frontier_3_42/resolved/assembly_report.json
- data/worlds/generated_frontier_3_42/resolved/compile_context.json
- data/worlds/generated_frontier_3_42/resolved/provenance_manifest.json
- data/worlds/generated_frontier_3_42/resolved/validation_report.json
- data/worlds/generated_frontier_3_42/resolved/world.resolved.yaml
- data/worlds/generated_frontier_3_42/world_compile_report.json
- data/worlds/simq_scale_stress_seed42/resolved/assembly_report.json
- data/worlds/simq_scale_stress_seed42/resolved/compile_context.json
- data/worlds/simq_scale_stress_seed42/resolved/provenance_manifest.json
- data/worlds/simq_scale_stress_seed42/resolved/validation_report.json
- data/worlds/simq_scale_stress_seed42/resolved/world.resolved.yaml
- data/worlds/simq_scale_stress_seed42/world_compile_report.json
- src/content/schema.py
- src/content_semantics/faction.py
- src/content_semantics/land_hazard.py
- src/core/state.py
- tests/integration/content/test_resource_region_coverage_corpus.py
- tests/mechanic_scenarios/test_land_takes_by_the_kind_that_stands_on_it.py
- tests/mechanic_scenarios/test_near_wild_is_survivable_deep_wild_is_not.py
- tests/unit/content/test_catalog.py
- tests/unit/content_semantics/test_semantics.py
- tests/unit/engine/test_own_peoples_places.py
- tests/unit/engine/test_rest_tile.py
- tests/unit/world/test_hazard_tolerance.py
- tests/unit/world/test_hazardous_land_kills_by_staying_in_it.py
- tests/unit/world/test_land_hazard.py
- tests/unit/world/test_regional_consequences.py
- tests/unit/world/test_spawn_monster_catalog_faction.py
- tests/unit/worldassembly/test_corpus_diversity.py
- tests/unit/worldassembly/test_home_land.py

## Completion Summary
What a hazard takes from a body follows its kind: the species row gives the share (0, a half, or all of it when nothing is named). Faction, role and side change nothing; the faction's own immunity field is gone. Nobody's home harms him any more: the bandits' road, the wardens' grove and the cult mages' hollow were corrected in content, and four worlds were generated again. Two cover patches of the grove went with the ground it gave up to the old mine.

The shares are first values, not balanced. Gear and shelter do not protect against land.
