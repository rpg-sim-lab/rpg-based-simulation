---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261225-AN-AIM-THAT-BRINGS-NOTHING-NEW-WEARIES-A-BODY
phase: open
date: 2026-12-25
tags: [cognition]
---

# TCK-20261225-AN-AIM-THAT-BRINGS-NOTHING-NEW-WEARIES-A-BODY

## Title
An aim that brings nothing new wearies a body

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 6; src M; layers 2

## Request Summary
Slice 7b: without it most lives become one small circle. Approved by the owner on 2026-12-25 (#1093 8062534127).

## Scope
1. Weariness from 0 to 1 per ambition kind, on the existing field: value plus the tick of its last change, no work per tick.
2. It rises by 0.083 x (1 - industry) per day since the last new thing, settled when a plan ends; +0.3 when the target is reached, +0.6 when the aim is given up; it fades by 0.02 a day. All in data; undead 0.
3. It lowers that kind's weight in the draw; when it passes the ambition's strength, the ambition ends.
4. The twin test is read again, to show what weariness adds.

## Out of Scope
Hunger, sleep, danger and everyday goals: weariness never touches them.

## Acceptance Criteria
- Arithmetic by unit test: industry 0 tires after about 16 days, 0.5 after about 46, from about 0.76 up never.
- Real kernel, starting from a saved high value: the aim ends and another is drawn; an undead body in the same place keeps its aim.
- Daily runs last 3 days and will not show it; the PR body says so.

## Related Tickets
- TCK-20261207-COGNITION-MILESTONE-AMBITIONS-PLANS-BELIEFS-AND-GROWTH-AFTER-M1
- TCK-20261225-THE-OLD-BOREDOM-RULE-IS-TAKEN-OUT
- TCK-20261225-A-FAILED-STEP-IS-ANSWERED-BY-A-SEEDED-CHOICE-AND-TWINS-ARE-COMPARED

## Related Docs
docs/plans/systemic_world/cognition_milestone_design.md; docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
None yet.

## Related Code Areas
Named in plan.md, read on the tree of the day.

## Assumptions / Open Questions
None beyond the first values in the build order.

## Durable state, lifecycle and clocks
The boredom field, keyed by ambition kind. Read by the draw; ends with the body.

## Problem
Nothing ends an aim that keeps succeeding without change.

## Approach
One reader and one writer on the plan's end.

## Revert Path
Revert the merge commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
