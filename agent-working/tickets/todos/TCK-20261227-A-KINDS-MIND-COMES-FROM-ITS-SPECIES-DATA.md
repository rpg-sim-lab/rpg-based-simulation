---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261227-A-KINDS-MIND-COMES-FROM-ITS-SPECIES-DATA
phase: open
date: 2026-12-27
tags: [cognition]
---

# TCK-20261227-A-KINDS-MIND-COMES-FROM-ITS-SPECIES-DATA

## Title
A kind's mind comes from its species data: a slime does not plan like an elf

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R3

## Estimate
files 22; src 51-150; layers 4

## Request Summary
Found by the lead in the review of #1443; read from the code on 2026-12-27, not yet counted in a world. The species data gives each kind an intelligence and perception tendency (human medium_high, wolf low, slime very_low), but no build path writes intelligence, wisdom or perception to a body. All bodies keep the default 5, so every kind has the same mind. The limits meant to come from it (projects, leads, concerns) are not connected at all: every body has the defaults (TCK-20261027-HUNGER-CAPACITY-DERIVATION-HAS-NO-LIVE-CALLER). This ticket sets the attributes; that ticket's part 2 connects the limits, after this one and before slice 6.

## Scope
1. First step: count intelligence, wisdom and perception per kind in the gate worlds' compiled states, and write the table here. If a path does set them, stop and report.
2. A table in data from the tendency words to attribute points, and the three attributes set from it wherever a body is built: compiled, spawned, born, risen.
3. Wisdom has no tendency word today: the plan proposes where it comes from (its own word per species, or an existing word) before code.
4. The table of what the formula would give each kind (places, leads, concerns), for the later connection.

## Out of Scope
Variation within a kind, aptitudes, new traits (TCK-20261207-COGNITION-C1-..., slice 9, which adds the spread to these means); strength, agility and vitality; the numbers of the capacity formula.

## Acceptance Criteria
- [ ] In a compiled world two kinds with different words have different intelligence, and the formula gives a wolf, a slime and an elf different limits; a species without a word fails at load.
- [ ] Real kernel, two kinds, with a control on equal minds: the cleverer caster's spell hits harder. (Holding more projects at once is accepted with part 2 of TCK-20261027.)
- [ ] Damage of magic users that moves through intelligence is listed, old and new.
- [ ] Old checkpoints restore unchanged.

## Related Tickets
- TCK-20261207-COGNITION-C1-BODIES-OF-ONE-KIND-VARY-IN-ATTRIBUTES-APTITUDES-TRAITS-AND-PHYSIQUE
- TCK-20261128-SPECIES-AGILITY-BANDS-ARE-NEVER-APPLIED-TO-COMPILED-BODIES
- TCK-20261227-A-HELD-QUEST-TAKES-NO-PLACE-AMONG-THE-GOALS

## Related Docs
- docs/plans/systemic_world/cognition_milestone_design.md
- docs/core/attributes_and_classes.md

## Related Stored Artifacts
None yet.

## Related Code Areas
src/strategy/cognition_capacity.py; src/core/builder.py; src/worldbuilding/compiler.py; src/engine/rpg_depth.py; data/content/living/species.yaml

## Assumptions / Open Questions
Before slice 6. The design review of slice 5 counts as its design input; the plan itself gets a design-fit check, because every build path is touched.

## Durable state, lifecycle and clocks
No new field: three existing attributes get their value at build and stay as they are.

## Problem
Every kind thinks with the same mind.

## Approach
As in Scope; the plan decides the code.

## Revert Path
Revert the pull request; no migration.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
