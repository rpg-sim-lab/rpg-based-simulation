---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261225-A-REGROUP-STEP-IS-READ-AS-A-PULL-TOWARD-A-FINISHED-GOAL
phase: open
date: 2026-12-25
tags: []
---

# TCK-20261225-A-REGROUP-STEP-IS-READ-AS-A-PULL-TOWARD-A-FINISHED-GOAL

## Title
A regroup step is read as a pull toward a finished goal

## Status
OPEN

## Tier
hotfix

## Type
bug

## Priority
P3

## Route
R1

## Estimate
files 1; src 0 lines; layers 1

## Request Summary
`test_a4_a_resolved_objective_gives_no_direction[6-True-goblin-43]` compares the held body's steps with its twin's. At tick 19 the held body takes one brain turn whose step goes to its group anchor, which lies on the same side as the finished target, so the row cannot tell the two apart. The same step happens with the same-pass second goal choice disabled.

## Scope
The row judges the step by its written target, and says why the held body gets a brain turn at tick 19 and its twin does not.

## Out of Scope
Any change to the regroup reflex or to the goal pass.

## Acceptance Criteria
1. The row passes without its strict marker on a run where no step is written toward the finished target.
2. It fails on a run where one is (control).
3. The ticket records why only the held body gets a brain turn at tick 19.

## Related Tickets
- TCK-20261223-A-FINISHED-GOAL-LEAVES-ITS-BODY-WITH-NO-GOAL-UNTIL-ITS-NEXT-GOAL-PASS

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
- tests/mechanic_scenarios/test_decided_flight_holds_and_resolved_goals_do_not_pull.py

## Assumptions / Open Questions
Why the two arms differ in whether they get a brain turn at tick 19 is not traced.

2026-12-25: the step at tick 19 no longer happens in this scene and the row's strict marker is removed. Before TCK-20261225-A-BODY-WITH-GOODS-AND-NO-GOAL-IS-WALKED-TO-THE-NEAREST-TOWN the body walked west to town for ticks 1-18 and the held arm alone took a group step (to (91.5, 44)) at tick 19; now both arms are fleeing at ticks 16-22 and run alike. The path changed, not the regroup rule or the row's reading, so this ticket's point stands for any run where such a step occurs.

2026-12-25: at ba74d3e42 the row passes on five hash seeds (all 21 rows of its family each time); no code change until a run shows such a step again.

## Durable state, lifecycle and clocks
None: a test reading.

## Problem
A step to the group anchor is counted as a pull because it points the same way.

## Approach
Read the step's written target, not its direction.

## Revert Path
Revert the commit.

## Implementation Notes
## Test Summary
## Files Changed
## Completion Summary
