---
status: active
layer: core
authority: P2
audience: agent
ticket_id: TCK-20261127-LIFE-STAGE-AGE-BOUNDARIES-MOVE-TO-DATA
phase: open
date: 2026-11-27
tags: [lifecycle]
---

# TCK-20261127-LIFE-STAGE-AGE-BOUNDARIES-MOVE-TO-DATA

## Title
The life-stage age boundaries move from src/ai/life_stage.py into data/.

## Status
OPEN

## Tier
hotfix

## Type
chore

## Priority
P3

## Request Summary
Filed by rpg-planner on 2026-11-27, SKIPPABLE per rpg-designer (review c34e8f1b). LifeStageService.get_stage_for_age hard-codes the boundaries (CHILD below 3,456,000 ticks, life_stage.py:53). Sim settings belong in data/.

## Scope
- Move the boundaries to a data file, loaded and validated; same values, so hash-equal.

## Out of Scope
- Changing the values.

## Acceptance Criteria
- No hard-coded boundary left; run hash equal.

## Related Tickets
- TCK-20261126-A-GROWN-MONSTER-CHILDS-OWN-NEWBORN-DEFAULTS-TO-CITIZEN
- overlap scan: none known.

## Related Docs
- docs/mechanics/01_entity_anatomy.md

## Related Stored Artifacts
- None.

## Related Code Areas
- src/ai/life_stage.py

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
