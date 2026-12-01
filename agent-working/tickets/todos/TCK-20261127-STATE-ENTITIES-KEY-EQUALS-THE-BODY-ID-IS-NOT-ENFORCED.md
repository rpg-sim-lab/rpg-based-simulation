---
status: active
layer: core
authority: P2
audience: agent
ticket_id: TCK-20261127-STATE-ENTITIES-KEY-EQUALS-THE-BODY-ID-IS-NOT-ENFORCED
phase: open
date: 2026-11-27
tags: [testing]
---

# TCK-20261127-STATE-ENTITIES-KEY-EQUALS-THE-BODY-ID-IS-NOT-ENFORCED

## Title
Nothing enforces that a body's key in state.entities equals its id.

## Status
OPEN

## Tier
hotfix

## Type
chore

## Priority
P3

## Request Summary
Filed by rpg-planner on 2026-11-27, SKIPPABLE per rpg-designer (DEATH-CLOSES f81047800 read). The DEATH-CLOSES _apply_death reads entity.id in place of the loop key. That holds by construction (ApplyPath._add_entities keys by ent.id and refuses duplicates; replacement keeps the key), but no validator or hard-law check enforces it.

## Scope
- Add a hard-law/validator check that state.entities[k].id == k for every k.

## Out of Scope
- Any behaviour change.

## Acceptance Criteria
- The check exists and passes on the corpus; a unit test shows a mismatch is caught.

## Related Tickets
- TCK-20261031-DEATH-CLOSES-NO-PROJECT
- overlap scan: none known.

## Related Docs
- docs/core/state.md

## Related Stored Artifacts
- None.

## Related Code Areas
- src/engine/apply.py, src/observability (hard laws)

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
