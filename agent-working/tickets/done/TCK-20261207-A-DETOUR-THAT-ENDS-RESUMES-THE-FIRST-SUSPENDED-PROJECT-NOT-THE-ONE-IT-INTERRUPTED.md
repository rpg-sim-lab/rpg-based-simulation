---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261207-A-DETOUR-THAT-ENDS-RESUMES-THE-FIRST-SUSPENDED-PROJECT-NOT-THE-ONE-IT-INTERRUPTED
phase: done
date: 2026-12-07
tags: []
---

# TCK-20261207-A-DETOUR-THAT-ENDS-RESUMES-THE-FIRST-SUSPENDED-PROJECT-NOT-THE-ONE-IT-INTERRUPTED

## Title
When a detour ends, the first SUSPENDED project resumes, not the project the detour interrupted

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
Designer D-b, at src/systems/strategic_systems/intelligence.py:1053-1055.

Found by rpg-designer while drafting the cognition design (draft §10). The draft is in the main checkout, .claude/handover/drafts/rpg-designer-cognition-design-b1-b7-v2.md, sha256 d6a598db...7f77. Inspected on origin/main 40f51a393; nothing was run. Routed at #1045 7471602931, and filed by rpg-planner on 2026-12-07. The line numbers are on 40f51a393 and must be re-checked before acting. The cognition build order puts this in C0 (defects and cleanup, no new behaviour). It is held until the cognition milestone unless rpg-planner pulls it forward.

## Scope
1. Confirm with a real-kernel test: a body with two suspended projects takes a detour from the second, and on detour end the first resumes.
2. Fix it so the interrupted project resumes. That needs a typed link from the detour to the project it interrupted.

## Out of Scope
- The cognition milestone's design (B1-B5). This ticket covers the defect only.
- Any change that moves a gate world before an own-job read under its own S9.

## Acceptance Criteria
- The cause is confirmed with file:line.
- The test shows the interrupted project resuming.
- Bible ch04 and the parity entry are updated.

## Related Tickets
- TCK-20261021-A-READMITTED-NEED-RESUMES-ITS-LIVE-PROJECT (the sibling resume defect)
- TCK-20261207-FULL-FEATURED-WORLD-TRACK-AFTER-M1 (the after-M1 track)

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/plans/systemic_world/roadmap.md §12.3 (cognition)

## Related Stored Artifacts
- none yet

## Related Code Areas
- src/systems/strategic_systems/intelligence.py
- src/core/strategic.py

## Assumptions / Open Questions
- rpg-designer rules the intended behaviour before any code, if the fix changes behaviour.
- Every run needs an S9 and rpg-planner's HOST GO.

## Durable state, lifecycle and clocks
The detour's link to the interrupted project becomes typed state, with its lifecycle ending at detour end.

## Problem
When a detour ends, the first SUSPENDED project resumes, not the project the detour interrupted.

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
Merged into TCK-20261207-COGNITION-C2-PLANS-PAUSE-FOR-PRESSING-NEEDS-AND-RESUME-AT-THEIR-STEP, which carries what is left: when a detour ends, resume the project it interrupted, not the first suspended one: cause confirmed at file and line, a test, Bible chapter 04 and the parity entry. Evidence for the merge: The plan-resume slice now resumes the interrupted project, and the clean-up ticket moved this defect into it (owner #1093 8062534127). Read on commit b8ad79791; nothing was run.

Approved by the owner on 2026-12-25 (#1093 8067514804):

```
Owner decision, 2026-12-25: to-do review.
He approved closing all 57 listed tickets
- TCK-20261207-A-DETOUR-THAT-ENDS-RESUMES-THE-FIRST-SUSPENDED-PROJECT-NOT-THE-ONE-IT-INTERRUPTED: merge into TCK-20261207-COGNITION-C2-PLANS-PAUSE-FOR-PRESSING-NEEDS-AND-RESUME-AT-THEIR-STEP
```
