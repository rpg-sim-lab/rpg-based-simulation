---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261201-M1-PLACES-SLICE-0-SPECIES-HOME-RANGE-AND-A-HOME-POSITION-AT-PLACEMENT
phase: open
date: 2026-12-01
tags: []
---

# TCK-20261201-M1-PLACES-SLICE-0-SPECIES-HOME-RANGE-AND-A-HOME-POSITION-AT-PLACEMENT

## Title
Item 4 slice 0: species home_range content and a home position at placement, no reader

## Status
INPROGRESS

## Tier
standard

## Type
feature

## Priority
P1

## Request Summary
Slice 0 of TCK-20261109-M1-PLACES-ARE-FOUND-FROM-PERCEPTION-AND-MEMORY (owner #715 7280814649, "Home ranges first"): land Item 6 stage R1's content field `species.home_range` (none, small, medium, large) and write `navigation.home_position` at placement for bodies of a kind whose range is not none, with no reader and `leash_radius` left at 0, so no decision moves. Designer rulings e6ec4317 and b5594205; plan at 1404b409b.

## Scope
1. `species.home_range` in the schema (vocabulary and load check), in `data/content/living/species.yaml` for every species, and in the kind-property gap check; no reader, no tiles table (that is R1).
2. Home position at placement: the classic compiler (the gate worlds' path) and the archetype-native spawn (`ArchetypeEntityFactory.build_entity`, which `build_risen` also uses). A newborn gets none (the mother's anchor copy is held, `_COPY_MOTHER_ANCHORS`). The generator's three spawn paths already write a home and a leash (8 to 10) and are not touched.
3. Tests: the content check, each path, a silent-ness test (every reader of `home_position` returns the same with the leash at 0, home set versus None). The equal-state-hash comparison on the gate worlds is a RESULT to run later.

## Out of Scope
- Any reader of the range, the tiles table, the leash retirement, RETURN_TO_RANGE (stage R1); starting knowledge and the places memory (slice 1 on).

## Acceptance Criteria
- Every species declares a home_range; a value outside the vocabulary is refused at load; the catalog fingerprint moves with it.
- A compiled or archetype-native body of a kind that keeps a home has home_position = its placement tile and leash_radius 0; a kind that keeps none, and a newborn, have home_position None.
- No decision reader changes its answer (leash 0): the silent-ness test.
- Result to run: the state hash on the gate worlds moves ONLY by `navigation.home_position` of the homed bodies (it is part of the canonical form already); any pin that moves is an owner ask.

## Related Tickets
- TCK-20261109-M1-PLACES-ARE-FOUND-FROM-PERCEPTION-AND-MEMORY (the item; stays open for its slices)

## Related Docs
- docs/plans/systemic_world/m1_kernel_spec_items_2_6.md (Item 6 stage R1), the item 4 plan (stored under the item's ticket)

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261109-M1-PLACES-ARE-FOUND-FROM-PERCEPTION-AND-MEMORY (1404b409b)

## Related Code Areas
- src/content/schema.py, src/content/validator.py, src/content/home_range.py, data/content/living/species.yaml, src/worldbuilding/compiler.py, src/entities/archetype_factory.py

## Assumptions / Open Questions
- The per-species values beyond the kernel spec's generic ones (people none, pack and camp kinds medium, grazers large, spiders small) are mine: troll medium, slime and spirit small, undead and lizardfolk none; dragonkin is small (it guards a place: owner item 7 D, #1045 7332882672). To be confirmed by the designer.

## Durable state, lifecycle and clocks
`navigation.home_position` already exists and is in the canonical form (always emitted, value None until now); it is written once at placement, never moved, read by nothing while the leash is 0. No new field, no clock.

## Problem
At t0 no compiled body has a home: the compiler writes no home_position or leash; so Q3(a)'s second clause (a body with a home range starts knowing the food places inside it) gives nothing at world start.

## Approach
Content field plus the placement write, no reader (see the plan). Revert: remove the field and the two placement writes.

## Revert Path
Remove `home_range` from the schema, the data and the gap check, and the two `home_position` writes; no state migration.

## Implementation Notes
## Test Summary
## Files Changed
## Completion Summary
