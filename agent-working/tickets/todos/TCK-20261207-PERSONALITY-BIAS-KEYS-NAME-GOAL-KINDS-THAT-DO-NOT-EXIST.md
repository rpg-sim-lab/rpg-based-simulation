---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261207-PERSONALITY-BIAS-KEYS-NAME-GOAL-KINDS-THAT-DO-NOT-EXIST
phase: open
date: 2026-12-07
tags: []
---

# TCK-20261207-PERSONALITY-BIAS-KEYS-NAME-GOAL-KINDS-THAT-DO-NOT-EXIST

## Title
Personality bias keys combat, flee, loot, trade and crafting match no GoalKind, so those biases never apply

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P3

## Request Summary
Designer D-a.

Found by rpg-designer while drafting the cognition design (draft §10). The draft is in the main checkout, .claude/handover/drafts/rpg-designer-cognition-design-b1-b7-v2.md, sha256 d6a598db...7f77. Inspected on origin/main 40f51a393; nothing was run. Routed at #1045 7471602931, and filed by rpg-planner on 2026-12-07. The line numbers are on 40f51a393 and must be re-checked before acting. The cognition build order puts this in C0 (defects and cleanup, no new behaviour). It is held until the cognition milestone unless rpg-planner pulls it forward.

## Scope
1. List every bias key in src/ai/personality.py and src/systems/strategic_systems/learning.py:13-45 (or src/systems/learning.py) against GoalKind.
2. Get the designer's ruling on remapping or deleting each dead key.
3. Add a test that every bias key names a real GoalKind.
4. Added 2027-01-01 (found by testing-planner): the factors themselves are numbers in code. Move the ones that stay into the strategy data (#715 6997644382).
5. Added 2027-01-01: bravery counts twice for starting a fight, once in the weights of the comparison (decision settings) and once in the factor on the goal's score. Ask rpg-designer whether the second one goes; the comparison of bids was meant to be the one place where bravery acts.

## Out of Scope
- The cognition milestone's design (B1-B5). This ticket covers the defect only.
- Any change that moves a gate world before an own-job read under its own S9.

## Acceptance Criteria
- The test fails on main and passes after the fix.
- Each key is remapped or deleted per the ruling.
- No factor is a number in code, and each trait acts on a choice in one place only, or the ticket says why in two.
- Any behaviour change is read under an S9.

## Related Tickets
- TCK-20261117-ROUTINE-BOOSTS-KEYED-SLEEP-AND-EATING-NEVER-MATCH-A-GOAL-KIND (the same class)
- TCK-20261207-FULL-FEATURED-WORLD-TRACK-AFTER-M1 (the after-M1 track)

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/plans/systemic_world/roadmap.md §12.3 (cognition)

## Related Stored Artifacts
- none yet

## Related Code Areas
- src/ai/personality.py
- src/systems/strategic_systems/learning.py, src/systems/learning.py

## Assumptions / Open Questions
- rpg-designer rules the intended behaviour before any code, if the fix changes behaviour.
- Every run needs an S9 and rpg-planner's HOST GO.

## Durable state, lifecycle and clocks
None new.

## Problem
Personality bias keys combat, flee, loot, trade and crafting match no GoalKind, so those biases never apply.

## Approach
Read it and confirm with file:line, then get the designer's ruling, then make the smallest fix with a test.

## Revert Path
Revert the fix commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
