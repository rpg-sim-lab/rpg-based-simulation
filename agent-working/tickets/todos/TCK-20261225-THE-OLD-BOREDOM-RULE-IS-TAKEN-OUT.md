---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261225-THE-OLD-BOREDOM-RULE-IS-TAKEN-OUT
phase: open
date: 2026-12-25
tags: [cognition]
---

# TCK-20261225-THE-OLD-BOREDOM-RULE-IS-TAKEN-OUT

## Title
The old boredom rule is taken out

## Status
OPEN

## Tier
standard

## Type
refactor

## Priority
P2

## Route
R2

## Estimate
files 4; src S; layers 1

## Request Summary
Slice 7a, may go early beside slice 2: a goal pass raises boredom by 0.1, every tick takes 0.05 away, so it never adds up, yet it lowers goal scores. Approved by the owner on 2026-12-25 (#1093 8062534127).

## Scope
Remove the raises, the fade per tick and the tax on goal scores. Remove the +5 and -2 steps in a function nobody calls. KEEP the field: weariness reuses it.

## Out of Scope
Weariness itself.

## Acceptance Criteria
- The PR body says which choices shift, from one real-kernel scenario with a control.
- Nothing writes or fades the field any more; the field still loads from saved states.

## Related Tickets
- TCK-20261207-COGNITION-MILESTONE-AMBITIONS-PLANS-BELIEFS-AND-GROWTH-AFTER-M1
- TCK-20261225-AN-AIM-THAT-BRINGS-NOTHING-NEW-WEARIES-A-BODY

## Related Docs
docs/plans/systemic_world/cognition_milestone_design.md; docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
None yet.

## Related Code Areas
Named in plan.md, read on the tree of the day.

## Assumptions / Open Questions
None beyond the first values in the build order.

## Durable state, lifecycle and clocks
The field stays, unwritten until slice 7b.

## Problem
A tax on every goal score that says nothing about the body.

## Approach
Delete.

## Revert Path
Revert the merge commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
