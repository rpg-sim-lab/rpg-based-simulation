---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF
phase: open
date: 2026-12-25
tags: [cognition]
---

# TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF

## Title
A body can set out for a place it knows or has heard of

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
files 8; src M; layers 2

## Request Summary
Slice 4, second PR: no goal takes a body to a place just to be there. Seeing the world, finding new land and reaching prey out of sight all need this one step. Approved by the owner on 2026-12-25 (#1093 8062534127).

## Scope
1. One scored goal with a target from the body's own memory or leads, never the true map.
2. It ends on arrival, when the way is closed, or when the place is seen gone.
3. The same step serves every kind; who uses it is data.

## Out of Scope
Plans and ambitions (slices 5 and 6). Learning places from others (C4). Searching for an unknown building.

## Acceptance Criteria
- Real kernel, two kinds: a body that knows a far place and has the goal arrives; a body that does not know it never sets out; a remembered place that is gone ends the goal.
- A second, different case is added by a data row only, with no code change.

## Related Tickets
- TCK-20261207-COGNITION-MILESTONE-AMBITIONS-PLANS-BELIEFS-AND-GROWTH-AFTER-M1
- TCK-20261210-SLEEP-GUILD-AND-ADVENTURE-TARGETS-COME-FROM-KNOWN-PLACES
- TCK-20261225-A-BODY-HOLDS-ONE-AMBITION-AND-ITS-PLAN-BIDS-FOR-ITS-TIME

## Related Docs
docs/plans/systemic_world/cognition_milestone_design.md; docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
None yet.

## Related Code Areas
Named in plan.md, read on the tree of the day.

## Assumptions / Open Questions
What pulls a body to a place before ambitions exist: rpg-designer. It may land with no user but the test and slice 6.

## Durable state, lifecycle and clocks
None new expected; the place record exists.

## Problem
Aims beyond the body's sight have no act that serves them.

## Approach
One scorer on the shared scale and the existing place reader; rpg-designer rules what gives it its score before slice 6 lands.

## Revert Path
Revert the merge commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
