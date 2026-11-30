---
status: active
layer: world
authority: P2
audience: agent
ticket_id: TCK-20261130-SPLIT-THE-BOSS-LAIR-AND-TERRITORY-SPAWN-FUNCTIONS-SO-THEIR-COMPLEXITY-CEILINGS-FALL
phase: open
date: 2026-11-30
tags: [lifecycle]
---

# TCK-20261130-SPLIT-THE-BOSS-LAIR-AND-TERRITORY-SPAWN-FUNCTIONS-SO-THEIR-COMPLEXITY-CEILINGS-FALL

## Title
Split BossService.check_for_boss_spawn, check_for_lair_spawn and CreatureTerritoryService.process_territories by step, so the code-health ceilings raised for the spawn-tile fix can be lowered

## Status
OPEN

## Tier
standard

## Type
refactor

## Priority
P3

## Request Summary
Filed by rpg-planner on 2026-11-30. SKIPPABLE, post-M1. It's the retiring ticket for a code-health ceiling raise asked of the owner for TCK-20261130-A-BODY-ENTERS-THE-WORLD-ON-A-TILE-IT-COULD-NOT-STAND-ON (lane C, branch rpg-body-enters-on-a-standable-tile at 82c6e6d9d).

That fix gives three callers a defined answer to "no tile to stand on" (a ruled branch, designer 6cad6b52), which adds complexity to functions that were already near their ceilings: check_for_boss_spawn 23 against 21, check_for_lair_spawn 18 against 16, process_territories 20 against 16. The post-spawn replace blocks are already extracted; the rest is the branch itself.

Overlap scan: the todos and search_docs found no open ticket naming these functions' complexity.

## Scope
1. Split each function by its real steps (eligibility, where to spawn, spawn, record), with typed inputs and outputs. No behaviour, RNG-draw or id-order change; the hashes stay equal.
2. Lower the three ceilings to the new values (the planner clears the baseline edit).

## Out of Scope
- Any change to when, where or what is spawned.

## Acceptance Criteria
- The three functions are at or under their old ceilings (21, 16, 16); the ceilings are lowered; tests/unit/world, the spawn-tile tests and the kernel pins are unchanged.

## Related Tickets
- TCK-20261130-A-BODY-ENTERS-THE-WORLD-ON-A-TILE-IT-COULD-NOT-STAND-ON

## Related Docs
- docs/guidelines/python_code_standard.md

## Related Stored Artifacts
- None.

## Related Code Areas
- src/world/boss.py, src/world/creature_territory.py

## Assumptions / Open Questions
- None.

## Durable state, lifecycle and clocks
- N/A: no state change.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
