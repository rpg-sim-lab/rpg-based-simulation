---
status: historical
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261207-TURNING-POINT-WRITERS-HAVE-NO-CALLER-AND-THE-CONTRACT-BETRAYAL-BRANCH-IS-UNREACHABLE
phase: done
date: 2026-12-07
tags: []
---

# TCK-20261207-TURNING-POINT-WRITERS-HAVE-NO-CALLER-AND-THE-CONTRACT-BETRAYAL-BRANCH-IS-UNREACHABLE

## Title
process_project_outcome and record_turning_point have no caller, and the contract betrayal branch can never run

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
Designer D-h. The contracts phase (src/engine/pipeline_phases/contracts.py:95) always passes success=True, so the betrayal branch is unreachable. Turning points (near_death, first_kill and others) are never written. Design B4 builds the writers.

Found by rpg-designer while drafting the cognition design (draft §10). The draft is in the main checkout, .claude/handover/drafts/rpg-designer-cognition-design-b1-b7-v2.md, sha256 d6a598db...7f77. Inspected on origin/main 40f51a393; nothing was run. Routed at #1045 7471602931, and filed by rpg-planner on 2026-12-07. The line numbers are on 40f51a393 and must be re-checked before acting. The cognition build order puts this in C0 (defects and cleanup, no new behaviour). It is held until the cognition milestone unless rpg-planner pulls it forward.

## Scope
1. Confirm with a grep and a real-run count that turning points are 0 on the gate worlds. The count needs an S9, or comes from an existing replay with A1's tool.
2. Get the designer's ruling: cut the betrayal branch, or make it reachable.
3. Record the B4 dependency.

## Out of Scope
- The cognition milestone's design (B1-B5). This ticket covers the defect only.
- Any change that moves a gate world before an own-job read under its own S9.

## Acceptance Criteria
- The zero count is confirmed from a real run or replay.
- The ruling is recorded.
- A test shows the reachable branch, or the branch is gone.

## Related Tickets
- (none)
- TCK-20261207-FULL-FEATURED-WORLD-TRACK-AFTER-M1 (the after-M1 track)

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/plans/systemic_world/roadmap.md §12.3 (cognition)

## Related Stored Artifacts
- none yet

## Related Code Areas
- src/engine/pipeline_phases/contracts.py
- src/systems/strategic_systems/intelligence.py:824-870

## Assumptions / Open Questions
- rpg-designer rules the intended behaviour before any code, if the fix changes behaviour.
- Every run needs an S9 and rpg-planner's HOST GO.

## Durable state, lifecycle and clocks
Turning points are durable; this is about their writers.

## Problem
process_project_outcome and record_turning_point have no caller, and the contract betrayal branch can never run.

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
Merged into TCK-20261207-COGNITION-C5A-TURNING-POINTS-RESHAPE-THE-SELF-MODEL-AND-AMBITIONS, which carries what is left: confirm the zero count of turning-point writes from a real run, rewrite the writers under the recorded ruling, and test the contract-betrayal branch or remove it. Evidence for the merge: Owner's verdict rewrites these unused turning-point writers inside the turning-points slice (#1093 8026826158). Read on commit b8ad79791; nothing was run.

Approved by the owner on 2026-12-25 (#1093 8067514804):

```
Owner decision, 2026-12-25: to-do review.
He approved closing all 57 listed tickets
- TCK-20261207-TURNING-POINT-WRITERS-HAVE-NO-CALLER-AND-THE-CONTRACT-BETRAYAL-BRANCH-IS-UNREACHABLE: merge into TCK-20261207-COGNITION-C5A-TURNING-POINTS-RESHAPE-THE-SELF-MODEL-AND-AMBITIONS
```
