---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261207-COMMITTED-INTENTION-HAS-A-READER-BUT-NO-PRODUCER-AND-NEVER-COMPLETES
phase: done
date: 2026-12-07
tags: []
---

# TCK-20261207-COMMITTED-INTENTION-HAS-A-READER-BUT-NO-PRODUCER-AND-NEVER-COMPLETES

## Title
CommittedIntention is read by goal choice but nothing produces it, and an active head never completes

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P3

## Request Summary
Designer D-c: src/core/strategic.py:707; intelligence.py:1266-1291 and :1499. Design B2 proposes retiring it into a Plan model. This ticket records the dead path and, until then, decides whether to cut the reader.

Found by rpg-designer while drafting the cognition design (draft §10). The draft is in the main checkout, .claude/handover/drafts/rpg-designer-cognition-design-b1-b7-v2.md, sha256 d6a598db...7f77. Inspected on origin/main 40f51a393; nothing was run. Routed at #1045 7471602931, and filed by rpg-planner on 2026-12-07. The line numbers are on 40f51a393 and must be re-checked before acting. The cognition build order puts this in C0 (defects and cleanup, no new behaviour). It is held until the cognition milestone unless rpg-planner pulls it forward.

## Scope
1. Confirm no producer on main, with a grep and a real-kernel count of bodies holding one.
2. Get the designer's ruling: cut the reader now (C0), or keep it until B2's Plan retires it.

## Out of Scope
- The cognition milestone's design (B1-B5). This ticket covers the defect only.
- Any change that moves a gate world before an own-job read under its own S9.

## Acceptance Criteria
- The count is reported.
- The ruling is recorded.
- If cut: tests are updated as an owner ask if any expectation moves.

## Related Tickets
- (none)
- TCK-20261207-FULL-FEATURED-WORLD-TRACK-AFTER-M1 (the after-M1 track)

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/plans/systemic_world/roadmap.md §12.3 (cognition)

## Related Stored Artifacts
- none yet

## Related Code Areas
- src/core/strategic.py
- src/systems/strategic_systems/intelligence.py

## Assumptions / Open Questions
- rpg-designer rules the intended behaviour before any code, if the fix changes behaviour.
- Every run needs an S9 and rpg-planner's HOST GO.

## Durable state, lifecycle and clocks
CommittedIntention is durable state with no writer; its lifecycle is the subject.

## Problem
CommittedIntention is read by goal choice but nothing produces it, and an active head never completes.

## Approach
Read it and confirm with file:line, then get the designer's ruling, then make the smallest fix with a test.

## Revert Path
Revert the fix commit.

## Implementation Notes

## Test Summary
None: closed without implementation.

## Files Changed
none — decision-only

## Completion Summary
Closed without implementation after the 2026-12-25 to-do review.

## Disposition
SUPERSEDED

## Disposition Rationale
Merged into TCK-20261207-COGNITION-C2-PLANS-PAUSE-FOR-PRESSING-NEEDS-AND-RESUME-AT-THEIR-STEP, which carries what is left: remove the committed-intention record that has a reader and no producer: report the count, record the ruling, and ask the owner before any test expectation moves. Evidence for the merge: Owner's dormant-code verdict removes this unused intention record inside the plan slice (#1093 8026826158). Read on commit b8ad79791; nothing was run.

Approved by the owner on 2026-12-25 (#1093 8067514804):

```
Owner decision, 2026-12-25: to-do review.
He approved closing all 57 listed tickets
- TCK-20261207-COMMITTED-INTENTION-HAS-A-READER-BUT-NO-PRODUCER-AND-NEVER-COMPLETES: merge into TCK-20261207-COGNITION-C2-PLANS-PAUSE-FOR-PRESSING-NEEDS-AND-RESUME-AT-THEIR-STEP
```
