---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261220-WORLD-BOSS-AND-MAGICAL-DEMONIC-KINDS-BECOME-SPECIES-IN-CONTENT
phase: open
date: 2026-12-20
tags: []
---

# TCK-20261220-WORLD-BOSS-AND-MAGICAL-DEMONIC-KINDS-BECOME-SPECIES-IN-CONTENT

## Title
World-boss and magical-demonic kinds become species in content, so no production body perceives with the unknown-kind baseline

## Status
OPEN

## Tier
standard

## Type
repair

## Priority
P2

## Route
R2

## Estimate
files 4; src 1-150; layers 2

## Request Summary
Filed by rpg-planner on 2026-12-20 from the fresh-eyes review of #1183 (finding F1); status OPEN, held until M1 closes. world_boss (boss.py:169, calamity.py:84) and magical_demonic_entity (calamity.py:64) are production kinds with no species entry, so under ruling B (2.210 item 3) they pass species_builder and perceive with the baseline senses. Both are behind flags that are OFF by default.

## Scope
1. rpg-designer rules what each kind is (a species with its own sense profile, a template over an existing species, or a label like bear/harpy/golem).
2. Per that ruling, add the content entries, or change the spawners to a declared species.
3. Then make species_builder strict for production callers (an unknown kind raises), keeping the lenient path only for named test fixtures, and remove the disclosure lines #1183 added.

Added 2026-12-26 with the life-stages move (TCK-20261127-LIFE-STAGE-AGE-BOUNDARIES-MOVE-TO-DATA), for scope 3 and criterion 2. Until then the generator's spawns and `species_builder` accept a kind with no species row (it gets no life stages; `species_builder` warns).

- Test labels with no species row, spawned through the generator, with their files (all under `tests/`):
  - goblin_warrior: integration/optimization/test_component_patch_apply_parity.py, unit/world/test_a_body_enters_the_world_on_a_standable_tile.py, unit/world/test_spawned_bodies_have_a_personality.py, unit/world/test_spawn_monster_catalog_faction.py
  - orc_warrior: unit/world/test_spawn_monster_catalog_faction.py
  - goblin_raider: unit/world/test_spawn_monster_catalog_faction.py, unit/ai/test_guild_need_scorer.py
  - bear: unit/world/test_mid_run_spawn_senses.py, unit/world/test_spawn_monster_catalog_faction.py
  - harpy: unit/world/test_spawned_bodies_have_a_personality.py, unit/world/test_spawn_monster_catalog_faction.py
  - golem, bandit: unit/world/test_spawn_monster_catalog_faction.py
  - monster: unit/world/test_spawned_entity_validity.py, unit/engine/test_mid_run_adds_never_reuse_an_entity_id.py, unit/progression/test_species_base_stats_preserved.py, unit/core/test_occupation_field.py
- Callers read by rpg-planner on 06dbe3da5: boss.py (world_boss, dragonkin), calamity.py (world_boss, magical_demonic_entity, its flag off), creature_territory.py (the kind of a living body), certification/scenarios.py (goblin), campaigns runner (hero species), survivor_rebuild (the survivor's kind). world_boss and magical_demonic_entity are on the non-living list.

## Out of Scope
- Any change to how a species in content perceives; any loosening of the all-species compile preflight.

## Acceptance Criteria
1. No production spawn site passes a kind that is not in content; a source scan pins it.
2. species_builder refuses an unknown kind outside the named fixture allowlist, with a test.
3. Gate worlds hash-equal (flags OFF), plus one flags-ON run showing the bodies build with their own profile.

## Related Tickets
- TCK-20261118-MID-RUN-SPAWNED-BODIES-SKIP-THE-SENSES-CHECK (PR #1183, review comment 7889279321)
- TCK-20261117-A-WORLD-BOSS-BODY-DECLARES-A-SPECIES (todos, OPEN): OVERLAP on the world_boss half (found 2026-12-21). One pickup does both: whoever takes either ticket delivers world_boss and magical_demonic_entity as content species and closes the other as merged into it.

## Related Docs
- docs/guidelines/intentional_divergences.md 2.210 item (3); docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- none

## Related Code Areas
- src/entities/checked_builder.py, src/systems/world_systems/generator.py, src/world/boss.py, src/world/calamity.py, tests/unit/**/test_v2entitybuilder_sites_check_senses.py

## Assumptions / Open Questions
- Held under #1093 7609112756 (no todo pickups until M1 closes) unless the owner or lead makes it an M1 item.

## Durable state, lifecycle and clocks
None new.

## Problem
Two production kinds perceive with a fallback that the law reserves for fixtures; one rule is applied two ways (strict elsewhere, lenient in species_builder).

## Approach
Designer ruling first, then content entries, then strict species_builder for production callers.

## Revert Path
Revert the PR; behaviour returns to the #1183 state.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
