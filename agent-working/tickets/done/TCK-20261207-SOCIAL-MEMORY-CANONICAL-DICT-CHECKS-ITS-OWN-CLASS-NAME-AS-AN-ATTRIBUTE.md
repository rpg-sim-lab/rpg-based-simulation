---
status: historical
layer: core
authority: P1
audience: agent
ticket_id: TCK-20261207-SOCIAL-MEMORY-CANONICAL-DICT-CHECKS-ITS-OWN-CLASS-NAME-AS-AN-ATTRIBUTE
phase: done
date: 2026-12-07
tags: []
---

# TCK-20261207-SOCIAL-MEMORY-CANONICAL-DICT-CHECKS-ITS-OWN-CLASS-NAME-AS-AN-ATTRIBUTE

## Title
SocialMemory.to_canonical_dict checks hasattr(self, "SocialMemory"), which is always false

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P3

## Request Summary
Designer D-f, at src/core/cognition.py around line 325.

Found by rpg-designer while drafting the cognition design (draft §10). The draft is in the main checkout, .claude/handover/drafts/rpg-designer-cognition-design-b1-b7-v2.md, sha256 d6a598db...7f77. Inspected on origin/main 40f51a393; nothing was run. Routed at #1045 7471602931, and filed by rpg-planner on 2026-12-07. The line numbers are on 40f51a393 and must be re-checked before acting. The cognition build order puts this in C0 (defects and cleanup, no new behaviour). It is held until the cognition milestone unless rpg-planner pulls it forward.

## Scope
1. Read it and confirm what the canonical dict drops.
2. Fix it so the canonical form includes the real fields, or cut SocialMemory if the designer rules it an empty shell (B3 proposes PersonBelief).
3. Add a round-trip test.

## Out of Scope
- The cognition milestone's design (B1-B5). This ticket covers the defect only.
- Any change that moves a gate world before an own-job read under its own S9.

## Acceptance Criteria
- The round-trip test passes.
- Any digest or hash change is an owner ask, if pinned fixtures move.

## Related Tickets
- (none)
- TCK-20261207-FULL-FEATURED-WORLD-TRACK-AFTER-M1 (the after-M1 track)

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/plans/systemic_world/roadmap.md §12.3 (cognition)

## Related Stored Artifacts
- none yet

## Related Code Areas
- src/core/cognition.py

## Assumptions / Open Questions
- rpg-designer rules the intended behaviour before any code, if the fix changes behaviour.
- Every run needs an S9 and rpg-planner's HOST GO.

## Durable state, lifecycle and clocks
Serialization of an existing durable model.

## Problem
SocialMemory.to_canonical_dict checks hasattr(self, "SocialMemory"), which is always false.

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
Merged into TCK-20261224-COGNITION-CUTS-THAT-MOVE-THE-STATE-HASH-LAND-IN-ONE-PR, which carries what is left: item P22: the canonical dict must not check its own class name as an attribute; round-trip test passes, and any moved hash or pinned fixture is an owner ask. Evidence for the merge: The hash-moving cuts ticket says this one closes with its item P22. Read on commit b8ad79791; nothing was run.

Approved by the owner on 2026-12-25 (#1093 8067514804):

```
Owner decision, 2026-12-25: to-do review.
He approved closing all 57 listed tickets
- TCK-20261207-SOCIAL-MEMORY-CANONICAL-DICT-CHECKS-ITS-OWN-CLASS-NAME-AS-AN-ATTRIBUTE: merge into TCK-20261224-COGNITION-CUTS-THAT-MOVE-THE-STATE-HASH-LAND-IN-ONE-PR
```
