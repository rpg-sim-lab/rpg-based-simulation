---
status: active
layer: world
authority: P2
audience: agent
ticket_id: TCK-20261126-THE-LEGACY-GUARD-SPAWN-PATH-GIVES-BODIES-NO-ARCHETYPE
phase: open
date: 2026-11-26
tags: [lifecycle]
---

# TCK-20261126-THE-LEGACY-GUARD-SPAWN-PATH-GIVES-BODIES-NO-ARCHETYPE

## Title
The legacy guard spawn path gives its bodies no archetype, so their newborns take the CITIZEN default instead of a declaration.

## Status
OPEN

## Tier
standard

## Type
refactor

## Priority
P3

## Request Summary
Filed by rpg-planner on 2026-11-26, DEFERRED until after M1 (owner #715 7187036170). rpg-designer classed it SKIPPABLE: P3, not M1-blocking.

Facts (inspected, rpg-implementer-3 and rpg-planner on births-2):
- 35 shipped PopulationSpec entries have no archetype_id (e.g. pop_0/1/2 hero/scout in crowded_frontier and dungeon_crawl, trading_pop_0 merchant).
- They spawn through _spawn_legacy_guard (src/worldassembly/entity_spawner.py:119), which bypasses build_entity's archetype_id stamp (archetype_factory.py:79).
- Births gives their newborns the declared NO_ARCHETYPE_DEFAULT (CITIZEN), and the births spy reports them as legacy_no_archetype.
- The loader refuses a legacy entry that spawns MONSTER for a breeding species, so the default is safe today.

## Scope
- Give each of the 35 legacy entries a real archetype (or retire the legacy guard path), with run hashes unchanged or the change explained.

## Out of Scope
- Changing newborn_role values.

## Acceptance Criteria
- No shipped population spawns without an archetype; legacy_no_archetype = 0 in the births spy.

## Related Tickets
- TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND
- TCK-20261126-A-GROWN-MONSTER-CHILDS-OWN-NEWBORN-DEFAULTS-TO-CITIZEN
- overlap scan: search_docs run 2026-11-26, no duplicate.

## Related Docs
- drafts/rpg-designer-newborn-role-combined-ruling.md (32e87cec) point 4

## Related Stored Artifacts
- None.

## Related Code Areas
- src/worldassembly/entity_spawner.py (_spawn_legacy_guard), src/worldassembly/resolver.py, data/worlds/*/world.yaml

## Assumptions / Open Questions
- Do all 35 map to existing archetypes, or do some need new ones?

## Durable state, lifecycle and clocks
- None new.

## Implementation Notes
- Not started.

## Test Summary
- None.

## Files Changed
- None.

## Completion Summary
- Open.
