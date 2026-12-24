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
Spawned bodies have no personality, and the read-only view loses a creature's territory maturity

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
files 8; src small; layers 3

## Request Summary
Found while planning TCK-20261203-LEVEL-UP-GAINS-STILL-BRANCH-ON-THE-HERO-ROLE; dispatched by rpg-planner 2026-12-24. The world compiler, the archetype factory, births and the entity spawner seed a personality; `EntityGenerator` and the campaign runner did not.

## Scope
Also (second defect, found by the scenario): `EntityState.to_readonly()` carries `territory_maturity` and the inventory's `max_weight` (found by the review), and a guard test covers every init field of each rebuilt component.

Every `EntityGenerator` builder and the campaign runner's heroes get `build_personality_for_entity` (world seed, faction id) and the action style from it. A guard test fails when a live builder sets no personality.

## Out of Scope
The level-up rule itself; survivor records that lack a bravery key; fixture builders in certification, perf, testing and the readiness harness.

## Acceptance Criteria
1. Each spawned body's personality is the draw for (world seed, id, faction), and its action style follows its bravery.
2. A camp respawn made by the kernel's tick has that personality; the same world seed gives the same value.
3. A live builder without a personality fails a test.
4. A rebuild of a component that leaves a field out fails a test; `territory_maturity` survives a kernel tick.

## Related Tickets
- TCK-20261203-LEVEL-UP-GAINS-STILL-BRANCH-ON-THE-HERO-ROLE
- TCK-20261224-THE-READ-ONLY-VIEW-EMPTIES-STATUS-EFFECTS-AND-THE-KERNEL-KEEPS-THE-VIEW (found here, filed, not fixed)

## Related Docs
docs/mechanics/01_entity_anatomy.md

## Related Stored Artifacts
None.

## Related Code Areas
src/systems/world_systems/generator.py; src/domains/campaigns/runner.py; src/content_semantics/personality.py; src/core/state.py

## Assumptions / Open Questions
- Camp respawn runs only with ENABLE_CREATURE_TERRITORY_LIFECYCLE ON (default OFF).
- `spawn_hero` and `spawn_goblin` are called by certification scenarios and by the SimQ calibration and lifecycle-score tools, so those runs change too.

## Durable state, lifecycle and clocks
No new field: the existing personality component is filled at spawn.

## Problem
A mid-run monster flees, holds its panic threshold and picks its action style as the most timid body in the world, whatever its faction.

Second: the read-only view rebuilt the identity component without `territory_maturity`, and the kernel keeps that view as its own bodies, so a creature's earned maturity was lost while its identity still held plain containers (a freshly built body). Only the creature-territory lifecycle reads the field, and its flag is off by default.

## Approach
Draw the personality as the archetype factory does, keyed by the world seed (the generator's own stream is seeded with seed + tick). Add the missing field to the rebuild.

## Revert Path
Revert the PR; no saved-format change.

## Implementation Notes
- q409: 1510 of 1511 passed; the camp scenario found no respawn. q412 (staged on a cadence tick) failed the same way. q414, a one-tick probe, showed the parent's maturity at 0.0 where 99.999 was staged.

## Test Summary

## Files Changed

## Completion Summary
