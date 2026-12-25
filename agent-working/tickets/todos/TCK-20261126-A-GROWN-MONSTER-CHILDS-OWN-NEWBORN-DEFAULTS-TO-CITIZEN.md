---
status: active
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20261126-A-GROWN-MONSTER-CHILDS-OWN-NEWBORN-DEFAULTS-TO-CITIZEN
phase: open
date: 2026-11-26
tags: [lifecycle]
---

# TCK-20261126-A-GROWN-MONSTER-CHILDS-OWN-NEWBORN-DEFAULTS-TO-CITIZEN

## Title
A grown MONSTER child has no archetype, so its own newborn falls back to CITIZEN: carry a child's community as a typed membership.

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P3

## Request Summary
Filed by rpg-planner on 2026-11-26, DEFERRED until after M1 (owner #715 7187036170). It is the generation-2 limit of the births newborn_role ruling (rpg-designer, drafts/rpg-designer-newborn-role-combined-ruling.md sha256 32e87cec; disclosed as item 5 of divergence 2.225).

Facts (inspected, rpg-implementer-3 at births-2 c791b3b2b):
- Births reads a newborn's role from the mother's archetype declaration (entity_archetypes.yaml newborn_role). A mother without an archetype_id gets NO_ARCHETYPE_DEFAULT (CITIZEN).
- A newborn carries no archetype_id (_newborn_properties copies faction_id, population_id, spawn_region and the profile ids only).
- Coming of age (src/ai/coming_of_age.py:140 via lifecycle.py:235) sets a drawn role only for a CITIZEN-role child, and writes no archetype id. A MONSTER newborn keeps MONSTER (lifecycle.py:221-232).
- CHILD to ADULT happens at 3,456,000 ticks (life_stage.py:53), about 691× a 5000 t run, so it's unreachable in M1 runs.
- So once reachable: a grown MONSTER child's own child would be CITIZEN (the old rule gave MONSTER). A grown CITIZEN child's child is CITIZEN under both rules.

## Scope
- Give a body a typed community membership, set at spawn from its archetype declaration and inherited at birth, and have births read it instead of the mother's archetype.
- Decide with rpg-designer where it lives (a typed identity field, not free-form properties) and how it hashes.

## Out of Scope
- Any change during M1, unless it becomes a hard issue blocking an M1 item.

## Acceptance Criteria
- A grown MONSTER child's newborn is MONSTER, through a typed field.
- A unit test over two generations.

## Related Tickets
- TCK-20261109-M1-BASIC-WILD-BIRTHS-FOR-EVERY-LIVING-KIND (births; newborn_role)
- TCK-20260902-COMING-OF-AGE-ARCHETYPE-CHOICE (done)
- TCK-20261126-THE-LEGACY-GUARD-SPAWN-PATH-GIVES-BODIES-NO-ARCHETYPE (the sibling gap)
- overlap scan: search_docs run 2026-11-26, no duplicate.

## Related Docs
- docs/guidelines/intentional_divergences.md §2.225 item 5

## Related Stored Artifacts
- None.

## Related Code Areas
- src/entities/archetype_factory.py (_newborn_properties, build_newborn), src/world/births.py, src/ai/coming_of_age.py, src/systems/lifecycle_systems/lifecycle.py

## Assumptions / Open Questions
- Should coming of age be able to change a body's community (a monster child raised in town)? Design call.

## Durable state, lifecycle and clocks
- New typed membership: set at spawn, inherited at birth, never cleared.

## Implementation Notes
- Not started.
- 2026-12-25, TCK-20261225-A-NEWBORN-GETS-NO-ARCHETYPE-SO-IT-NEVER-HELPS-ITS-OWN: a newborn now carries its species' newborn archetype id, so a grown raider's child keeps the raider role. Left here: the typed membership, and the goblin archer and scout lines, which can flip from CITIZEN to MONSTER at the grandchild.

## Test Summary
- None.

## Files Changed
- None.

## Completion Summary
- Open.
