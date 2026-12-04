---
status: active
layer: world
authority: P2
audience: agent
ticket_id: TCK-20261128-SPECIES-AGILITY-BANDS-ARE-NEVER-APPLIED-TO-COMPILED-BODIES
phase: open
date: 2026-11-28
tags: [lifecycle]
---

# TCK-20261128-SPECIES-AGILITY-BANDS-ARE-NEVER-APPLIED-TO-COMPILED-BODIES

## Title
Species agility bands and stat_profiles attribute_bias are declared in content but never applied to compiled bodies.

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
Filed by rpg-planner on 2026-11-28, BACKLOG (rpg-designer: not HARD, a declared-trait wiring gap with a balance/variety loss). Found by rpg-implementer during PERC-02b (inspected): species.yaml attribute_tendencies agility bands (e.g. :189/:212/:278) and stat_profiles.yaml attribute_bias (schema.py:162 is its only reference) are never turned into attributes.agility or readiness_speed for a compiled body. So every body runs on the default readiness_speed 10.0 (state.py:429) until it levels (leveling.py:107).

## Scope
- Apply the declared bands/bias to compiled bodies' attributes (deterministic, seeded), and through them to the derived stats.

## Out of Scope
- New bands or values.

## Acceptance Criteria
- A compiled body's agility (and readiness_speed) follows its species' declared band; a table test per band.
- Lands WITH or AFTER TCK-20261128-AN-ENGAGEMENT-HOLDS-FOR-THE-HITTERS-OBSERVED-BLOW-INTERVAL (slower kinds would otherwise exceed the engagement hold).

## Related Tickets
- TCK-20261128-AN-ENGAGEMENT-HOLDS-FOR-THE-HITTERS-OBSERVED-BLOW-INTERVAL
- overlap scan: none known.

## Related Docs
- docs/mechanics/01_entity_anatomy.md

## Related Stored Artifacts
- None.

## Related Code Areas
- src/worldbuilding/compiler.py, src/entities/archetype_factory.py, src/progression/leveling.py

## Assumptions / Open Questions
- Run hashes move on every world.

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
