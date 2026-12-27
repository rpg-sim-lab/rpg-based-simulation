---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261226-LIVE-SPAWN-PATHS-STAMP-AN-ARCHETYPE-ID
phase: open
date: 2026-12-26
tags: [lifecycle]
---

# TCK-20261226-LIVE-SPAWN-PATHS-STAMP-AN-ARCHETYPE-ID

## Title
Live spawn paths stamp an archetype id on the bodies they make

## Status
OPEN

## Tier
standard

## Type
refactor

## Priority
P3

## Route
R2

## Estimate
files 10; src M; layers 2

## Request Summary
PR 2 of TCK-20261126-THE-LEGACY-GUARD-SPAWN-PATH-GIVES-BODIES-NO-ARCHETYPE. Bodies made during a run by spawn_*, boss, territory and calamity paths carry no archetype id.

## Scope
- A body copied from a parent takes the parent's archetype; a fresh one the species' newborn_archetype; neither: refused with the kind named.
- World boss and calamity creature get own rows at help value 0.0 with today's profiles.
- Stamp the id only.

## Out of Scope
- Factory build or stat changes on these paths: TCK-20261001-SPAWN-AND-DERIVATION-HOLD-INCOMPATIBLE-DERIVED-STAT-MODELS.
- TCK-20261126-A-GROWN-MONSTER-CHILDS-OWN-NEWBORN-DEFAULTS-TO-CITIZEN (needs typed community membership).

## Acceptance Criteria
- After lair, boss, territory and calamity spawns every body carries an archetype id.
- Stats of those bodies are unchanged.
- A territory mob's newborn role change (CITIZEN to MONSTER where the row says so) is reported.
- No archetype id string is added to src.

## Related Tickets
- TCK-20261126-THE-LEGACY-GUARD-SPAWN-PATH-GIVES-BODIES-NO-ARCHETYPE (parent)
- TCK-20261226-RECIPES-NAME-AN-ARCHETYPE-SO-HEROES-AND-MERCHANTS-CARRY-ONE (first)

## Related Docs
- docs/world/assembly_contract.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261126-THE-LEGACY-GUARD-SPAWN-PATH-GIVES-BODIES-NO-ARCHETYPE/ (plan.md "PR 2", investigation.md, test_plan.md, design_fit_reply.md)

## Related Code Areas
- src/systems/world_systems/generator.py, src/world/boss.py, src/world/calamity.py, src/world/creature_territory.py

## Assumptions / Open Questions
- How data names the boss and calamity rows without an id string in src: settle in this ticket's plan.

## Durable state, lifecycle and clocks
`identity.properties["archetype_id"]` on the body: set at creation, never rewritten.

## Problem
Spawned bodies have no archetype, so their help value and newborn role fall to defaults.

## Approach
One helper picks the id from the parent or the species; each spawn path stamps it.

## Revert Path
Revert the merge commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
