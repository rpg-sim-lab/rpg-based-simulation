---
status: historical
layer: core
authority: P1
audience: agent
ticket_id: TCK-20261225-THE-BIBLES-STAMINA-NUMBERS-DIFFER-FROM-THE-CODE
phase: done
date: 2026-12-25
tags: []
---

# TCK-20261225-THE-BIBLES-STAMINA-NUMBERS-DIFFER-FROM-THE-CODE

## Title
The Bible's stamina numbers differ from the code

## Status
DONE

## Tier
hotfix

## Type
repair

## Priority
P3

## Route
R0

## Estimate
files 1; src none; layers 1

## Request Summary
rpg-designer found four stamina numbers in chapter 01 that differ from the source.

## Scope
Correct chapter 01 to the source: move 3, attack 8, harvest 5, regeneration 2 per tick and 8 when resting. No behaviour change.

## Out of Scope
Moving these numbers to data.

## Acceptance Criteria
- The four numbers in chapter 01 equal StaminaComponent.

## Related Tickets
None.

## Related Docs
docs/mechanics/01_entity_anatomy.md

## Related Stored Artifacts
None yet.

## Related Code Areas
src/core/state.py (StaminaComponent)

## Assumptions / Open Questions
The Bible wins in doubt, so its history was checked: the source has held these values since StaminaComponent was first added (2026-04-29); the chapter came later (2026-05-15) with other numbers. No divergence entry names a reason. So the chapter is the mistake.

## Durable state, lifecycle and clocks
None.

## Problem
Readers of the Bible count with wrong costs (src/core/state.py:96, docs/mechanics/01_entity_anatomy.md:102).

## Approach
Edit the chapter.

## Revert Path
Revert the commit.

## Implementation Notes
Chapter 01 now reads move 3, attack 8, harvest 5, regeneration 2 per tick and 8 at rest.

## Test Summary
None: docs only.

## Files Changed
docs/mechanics/01_entity_anatomy.md

## Completion Summary
The four numbers in chapter 01 equal the source's. No behaviour change.
