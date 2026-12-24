---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261224-RESPAWNED-BODIES-AND-BOSSES-ARE-MADE-WITHOUT-A-PERSONALITY
phase: open
date: 2026-12-24
tags: [world, combat]
---

# TCK-20261224-RESPAWNED-BODIES-AND-BOSSES-ARE-MADE-WITHOUT-A-PERSONALITY

## Title
Bodies made by EntityGenerator and the campaign runner's heroes have no personality, so their bravery is 0.0

## Status
INPROGRESS

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 5; src small; layers 2

## Request Summary
Found while planning TCK-20261203-LEVEL-UP-GAINS-STILL-BRANCH-ON-THE-HERO-ROLE; dispatched by rpg-planner 2026-12-24. The world compiler, the archetype factory, births and the entity spawner seed a personality; `EntityGenerator` and the campaign runner did not.

## Scope
Every `EntityGenerator` builder and the campaign runner's heroes get `build_personality_for_entity` (world seed, faction id) and the action style from it. A guard test fails when a live builder sets no personality.

## Out of Scope
The level-up rule itself; survivor records that lack a bravery key; fixture builders in certification, perf, testing and the readiness harness.

## Acceptance Criteria
1. Each spawned body's personality is the draw for (world seed, id, faction), and its action style follows its bravery.
2. A camp respawn made by the kernel's tick has that personality; the same world seed gives the same value.
3. A live builder without a personality fails a test.

## Related Tickets
- TCK-20261203-LEVEL-UP-GAINS-STILL-BRANCH-ON-THE-HERO-ROLE

## Related Docs
docs/mechanics/01_entity_anatomy.md

## Related Stored Artifacts
None.

## Related Code Areas
src/systems/world_systems/generator.py; src/domains/campaigns/runner.py; src/content_semantics/personality.py

## Assumptions / Open Questions
- Camp respawn runs only with ENABLE_CREATURE_TERRITORY_LIFECYCLE ON (default OFF).
- `spawn_hero` and `spawn_goblin` are called by certification scenarios and by the SimQ calibration and lifecycle-score tools, so those runs change too.

## Durable state, lifecycle and clocks
No new field: the existing personality component is filled at spawn.

## Problem
A mid-run monster flees, holds its panic threshold and picks its action style as the most timid body in the world, whatever its faction.

## Approach
Draw the personality as the archetype factory does, keyed by the world seed (the generator's own stream is seeded with seed + tick).

## Revert Path
Revert the PR; no saved-format change.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
