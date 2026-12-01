---
status: active
layer: core
authority: P2
audience: agent
ticket_id: TCK-20261127-ARCHETYPE-AND-POPULATION-ARE-TYPED-IDENTITY-FIELDS
phase: open
date: 2026-11-27
tags: [lifecycle]
---

# TCK-20261127-ARCHETYPE-AND-POPULATION-ARE-TYPED-IDENTITY-FIELDS

## Title
A body's archetype_id and population_id become typed identity fields, not free-form properties; plus the stale resolver comment.

## Status
OPEN

## Tier
standard

## Type
refactor

## Priority
P2

## Request Summary
Filed by rpg-planner on 2026-11-27, SKIPPABLE per rpg-designer (births ruling 9b06026c). Births (TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND) makes the classic compile stamp identity.properties["archetype_id"], which the spawner path already does, and population_id is already stamped. Both carry durable meaning in free-form properties. Also: EntityIdentityResolver's comment says ".archetype_id is read in tactical.py", which is stale (tactical has no archetype read).

## Scope
- Typed archetype_id and population_id on the identity component; readers move to them; the properties keys are retired.
- Fix the stale resolver comment.

## Out of Scope
- Changing what reads them.

## Acceptance Criteria
- No reader of properties["archetype_id"] or properties["population_id"] remains; the canonical-hash change is attributed.

## Related Tickets
- TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND
- TCK-20261126-A-GROWN-MONSTER-CHILDS-OWN-NEWBORN-DEFAULTS-TO-CITIZEN
- overlap scan: none known.

## Related Docs
- docs/core/entities.md

## Related Stored Artifacts
- None.

## Related Code Areas
- src/entities/identity_resolver.py, src/worldbuilding/compiler.py, src/entities/archetype_factory.py

## Assumptions / Open Questions
- None.

## Durable state, lifecycle and clocks
- None new unless stated in Scope.

## Implementation Notes
- Not started.

## Test Summary
- None.

## Files Changed
- None.

## Completion Summary
- Open.
