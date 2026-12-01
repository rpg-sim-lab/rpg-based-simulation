---
status: active
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20261130-A-RISEN-RAID-OR-SPAWNED-BODY-WAITS-FOR-ITS-FIRST-DECISION
phase: open
date: 2026-11-30
tags: [cognition]
---

# TCK-20261130-A-RISEN-RAID-OR-SPAWNED-BODY-WAITS-FOR-ITS-FIRST-DECISION

## Title
A risen, raid or spawned body waits up to nine ticks for its first decision, because the body stores no birth tick

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P3

## Request Summary
Filed by rpg-planner on 2026-11-30. SKIPPABLE (rpg-designer, drafts/rpg-designer-newborn-flee-ruling.md 7b668cf8, R2). Found by TCK-20261129-A-NEWBORN-IN-SIGHT-OF-HOSTILES-DOES-NOT-FLEE-FOR-ITS-FIRST-TEN-TICKS; text by rpg-implementer-3.

A body that enters the world through the undead rise, a raid or a spawn first decides on its cadence turn, (tick + id) % 10 == 0, as a newborn did before R2. SpawnSource is beside the update and isn't stored on the body, so the scheduler can't tell that such a body is new. Inspected only.

Overlap scan: search_docs and the todos (risen, raid, spawn, first decision, cadence) found only the newborn ticket and TCK-20261020-A-PURSUING-HOSTILE-WAKES-ITS-TARGET (the wider wake, parked by the owner). Neither covers this.

## Scope
1. Decide whether such a body needs a typed first tick on its lifecycle (a data-model change), or whether the wait is acceptable. The designer rules.
2. If needed: the field, its writers (rise, raid, spawn), and the scheduler rule, with the tests of R2 repeated for these bodies.

## Out of Scope
- AGENCY-07 (unchanged), and the wider wake for any idle body.

## Acceptance Criteria
- The ruling is recorded. If a field is added: a typed model, a lifecycle, tests, and no change to a world without such bodies.

## Related Tickets
- TCK-20261129-A-NEWBORN-IN-SIGHT-OF-HOSTILES-DOES-NOT-FLEE-FOR-ITS-FIRST-TEN-TICKS
- TCK-20261020-A-PURSUING-HOSTILE-WAKES-ITS-TARGET

## Related Docs
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- .claude/handover/drafts/rpg-designer-newborn-flee-ruling.md (7b668cf8)

## Related Code Areas
- src/engine/scheduler.py, src/core/state.py (lifecycle)

## Assumptions / Open Questions
- Whether it's worth a data-model change is the designer's.

## Durable state, lifecycle and clocks
- To be stated at plan time, if a typed first tick is added.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
