---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20270101-FOUNDERS-CARRY-THE-TRAITS-OF-THEIR-ARCHETYPE
phase: inprogress
date: 2027-01-01
tags: []
---

# TCK-20270101-FOUNDERS-CARRY-THE-TRAITS-OF-THEIR-ARCHETYPE

## Title
Founders of a world carry the traits of their archetype

## Status
INPROGRESS

## Tier
standard

## Type
fix

## Priority
P1

## Request Summary
A creature placed when a world is compiled has none of the traits its archetype declares; one spawned later has them. So a mage that stood there from the start has no feeling for magic. This is step 0 of TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR, taken out as the first part of TCK-20270101-HOW-A-CREATURE-STRIKES-EPIC, whose skills ask for these traits.

## Scope
1. A founder gets the traits of its population's profile, from the same source and by the same rule as its coin and items.
2. Fireball asks for a feeling for magic beside wits.

## Out of Scope
Random birth traits; a trait for a camp's creatures whose population has no profile; what a creature has already learned.

## Acceptance Criteria
- In a compiled world every founder's traits equal its profile's; a founder mage and a spawned mage of one archetype have the same traits.
- At the same level-up the mage learns Fireball and a farmer does not, in the real kernel, with a control.
- A population without a profile changes nothing.
- No trait id of the catalogue is a word another reader of a body's traits looks for.
- A saved body that knows Fireball keeps it.

## Related Tickets
- TCK-20270101-HOW-A-CREATURE-STRIKES-EPIC
- TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR (the random birth traits stay there)
- TCK-20261227-SKILLS-BY-NATURE-AND-NEED (done; what a skill requires exists since then)

## Related Docs
- docs/mechanics/01_entity_anatomy.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20270101-FOUNDERS-CARRY-THE-TRAITS-OF-THEIR-ARCHETYPE/

## Related Code Areas
the making of a founder in world building; the skills data

## Assumptions / Open Questions
None.

## Implementation Notes
In work.
