---
status: active
layer: core
authority: P1
audience: agent
ticket_id: TCK-20261207-THE-LEVEL-TO-NUMBER-SCALE-IS-COPIED-TWICE-AND-ONE-COPY-LACKS-MEDIUM-LOW
phase: open
date: 2026-12-07
tags: []
---

# TCK-20261207-THE-LEVEL-TO-NUMBER-SCALE-IS-COPIED-TWICE-AND-ONE-COPY-LACKS-MEDIUM-LOW

## Title
The level-to-number scale is hard-coded in two places, and the motivation copy lacks medium_low, so that level reads as 0.0

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P3

## Request Summary
Designer defect D-j, from cognition design v5 (main checkout .claude/handover/drafts/rpg-designer-cognition-design-b1-b7-v5.md, sha256 79e0b246…7021). Checked by rpg-planner on origin/main 40f51a393 (inspected):
- src/world/motivation/pressure_resolver.py:25-34 `_LEVEL_TO_FLOAT` has very_high … none but no `medium_low`, so a value of medium_low reads as unknown (0.0).
- src/world/perception/gate.py:37 holds a second copy of the scale, plus a ladder at :56.
- data/content/living/cognition_profiles.yaml uses medium_low (abstraction of opportunistic_humanoid). No need or drive reads medium_low through pressure_resolver today, so it is **latent**. The cognition ambition readers (design §2 abstraction bands) would hit it.
The lead put it in cognition C0 (#1045, 2026-12-07). Filed by rpg-planner.

## Scope
1. One ordinal level scale, declared in data, with the full order including both low_medium and medium_low. Both code copies read it.
2. An unknown level is an error naming the value, not a silent 0.0.
3. Tests: every level used anywhere in data/content resolves; an unknown level raises.

## Out of Scope
- Changing any level's numeric value. If unifying the two copies moves a value, that's an owner ask, listed first.

## Acceptance Criteria
- One scale in data; both readers use it; medium_low resolves.
- A test fails on an unknown level.
- Gate-world state hashes are unchanged (a twin under an S9), or every change is explained.

## Related Tickets
- TCK-20261207-FULL-FEATURED-WORLD-TRACK-AFTER-M1
- the cognition milestone C0 slice (to be filed)

## Related Docs
- docs/plans/systemic_world/roadmap.md §12.3

## Related Stored Artifacts
- /mnt/data2/rpg-measure/cognition_part_a/spec_review_cognition_design_v4.md (finding 14, ordinal order)

## Related Code Areas
- src/world/motivation/pressure_resolver.py
- src/world/perception/gate.py
- data/content/living/

## Assumptions / Open Questions
- Whether the two copies' numbers agree for every shared key. Check them first.

## Durable state, lifecycle and clocks
None. Read-only lookup tables.

## Problem
Two hand-kept copies of one scale. One misses a level that the data uses.

## Approach
Move the scale to data, read it in both places, and raise on unknown values.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
