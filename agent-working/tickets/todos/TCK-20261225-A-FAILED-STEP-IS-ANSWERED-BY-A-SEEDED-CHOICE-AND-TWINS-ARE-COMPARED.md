---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261225-A-FAILED-STEP-IS-ANSWERED-BY-A-SEEDED-CHOICE-AND-TWINS-ARE-COMPARED
phase: open
date: 2026-12-25
tags: [cognition]
---

# TCK-20261225-A-FAILED-STEP-IS-ANSWERED-BY-A-SEEDED-CHOICE-AND-TWINS-ARE-COMPARED

## Title
A failed step is answered by a seeded choice, and near-twins are compared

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
files 10; src M; layers 3

## Request Summary
Slice 7: a failure today leads to a fixed three retries and a re-plan, so it changes nothing in a life. Approved by the owner on 2026-12-25 (#1093 8062534127).

## Scope
1. The table of answers (again, other target, other plan, put off, give up) with weights by number of failures, in data: 3/3/2/1/1, 2/4/2/1/1, 0/3/3/2/3.
2. A failed target is skipped for a day. Putting off weakens the ambition by 0.1; a success with something new strengthens it by 0.2.
3. Events x ambition in one table, so that C5a adds only rows.
4. The twin test: 20 bodies of one kind in one small world, only id and tile different; a town person and a wolf; chance on against off; the long run of slice 3.

## Out of Scope
Weariness (7b). Near death and kin lost as causes (C5a).

## Acceptance Criteria
- Real kernel, two kinds: each answer happens when it is possible and never when it is not.
- The twin test is reported with no target number; the same seed twice is identical; a wolf still spends its time like a wolf.
- A second, different case is added by a data row only, with no code change.

## Related Tickets
- TCK-20261207-COGNITION-MILESTONE-AMBITIONS-PLANS-BELIEFS-AND-GROWTH-AFTER-M1
- TCK-20261225-A-BODY-HOLDS-ONE-AMBITION-AND-ITS-PLAN-BIDS-FOR-ITS-TIME
- TCK-20261225-AN-AIM-THAT-BRINGS-NOTHING-NEW-WEARIES-A-BODY
- TCK-20261207-COGNITION-C5A-TURNING-POINTS-RESHAPE-THE-SELF-MODEL-AND-AMBITIONS

## Related Docs
docs/plans/systemic_world/cognition_milestone_design.md; docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
None yet.

## Related Code Areas
Named in plan.md, read on the tree of the day.

## Assumptions / Open Questions
None beyond the first values in the build order.

## Durable state, lifecycle and clocks
The count of failed steps in a row, on the ambition, set to 0 by a finished step; and the skipped target with its tick; the skip ends after a day.

## Problem
Two near-equal bodies live near-equal lives.

## Approach
One small choice function reading the table; the draw uses the registered sub-ids.

## Revert Path
Revert the merge commit.

## Implementation Notes
**2026-12-28, rpg-planner (old tickets sorted for the creature-building milestone, owner #1093 8142389065): priority P1 -> P2.** Follows the ambition ticket.

## Test Summary

## Files Changed

## Completion Summary
