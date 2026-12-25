---
status: historical
layer: core
authority: P1
audience: agent
ticket_id: TCK-20261207-GENETICS-IS-COMPUTED-BUT-NEVER-APPLIED-AND-ATTRIBUTE-BIAS-IS-UNREAD
phase: done
date: 2026-12-07
tags: []
---

# TCK-20261207-GENETICS-IS-COMPUTED-BUT-NEVER-APPLIED-AND-ATTRIBUTE-BIAS-IS-UNREAD

## Title
Genetics is computed at birth but never applied, the species attribute_bias is never read, and veterancy has no producer

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P3

## Request Summary
Designer D-g, CORRECTED by the v4 spec review (2026-12-07): `GeneticsSystem.apply_genetic_profile` (src/systems/lifecycle_systems/genetics.py:54) has no caller. `_combined_genetics` is a different function, at src/core/builder.py:86; it IS called at builder.py:710 and stores a genetic_profile that nothing applies. schema.py:194 attribute_bias is unread. Design B5 and W2 would use both.

Found by rpg-designer while drafting the cognition design (draft §10). The draft is in the main checkout, .claude/handover/drafts/rpg-designer-cognition-design-b1-b7-v2.md, sha256 d6a598db...7f77. Inspected on origin/main 40f51a393; nothing was run. Routed at #1045 7471602931, and filed by rpg-planner on 2026-12-07. The line numbers are on 40f51a393 and must be re-checked before acting. The cognition build order puts this in C0 (defects and cleanup, no new behaviour). It is held until the cognition milestone unless rpg-planner pulls it forward.

## Scope
1. Confirm each with a grep and file:line.
2. Record it on the W2 ticket as an input.
3. Either cut the dead code or keep it behind B5's design. This is the designer's ruling; no behaviour change in C0.

## Out of Scope
- The cognition milestone's design (B1-B5). This ticket covers the defect only.
- Any change that moves a gate world before an own-job read under its own S9.

## Acceptance Criteria
- Each dead path is confirmed and the ruling is recorded.
- The W2 ticket is linked.

## Related Tickets
- TCK-20261207-CONTENT-IS-ENRICHED-WITH-VARIATION-WITHIN-A-KIND-AND-POPULATED-VALUES
- TCK-20261207-FULL-FEATURED-WORLD-TRACK-AFTER-M1 (the after-M1 track)

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/plans/systemic_world/roadmap.md §12.3 (cognition)

## Related Stored Artifacts
- none yet

## Related Code Areas
- src/systems/lifecycle_systems/genetics.py
- the content schema

## Assumptions / Open Questions
- rpg-designer rules the intended behaviour before any code, if the fix changes behaviour.
- Every run needs an S9 and rpg-planner's HOST GO.

## Durable state, lifecycle and clocks
None changed here.

## Problem
Genetics is computed at birth but never applied, the species attribute_bias is never read, and veterancy has no producer.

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
Merged into TCK-20261207-COGNITION-C1-BODIES-OF-ONE-KIND-VARY-IN-ATTRIBUTES-APTITUDES-TRAITS-AND-PHYSIQUE, which carries what is left: apply genetics at birth, give `attribute_bias` a reader or remove it, record the ruling on each dead path and link the W2 ticket. Evidence for the merge: C1 applies genetics at birth, so it settles the uncalled function; attribute_bias must be added to its scope. Read on commit b8ad79791; nothing was run.

Approved by the owner on 2026-12-25 (#1093 8067514804):

```
Owner decision, 2026-12-25: to-do review.
He approved closing all 57 listed tickets
- TCK-20261207-GENETICS-IS-COMPUTED-BUT-NEVER-APPLIED-AND-ATTRIBUTE-BIAS-IS-UNREAD: merge into TCK-20261207-COGNITION-C1-BODIES-OF-ONE-KIND-VARY-IN-ATTRIBUTES-APTITUDES-TRAITS-AND-PHYSIQUE
```
