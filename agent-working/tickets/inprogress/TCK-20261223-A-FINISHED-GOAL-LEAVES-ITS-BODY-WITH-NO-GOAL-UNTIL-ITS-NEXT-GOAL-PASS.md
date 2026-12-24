---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261223-A-FINISHED-GOAL-LEAVES-ITS-BODY-WITH-NO-GOAL-UNTIL-ITS-NEXT-GOAL-PASS
phase: inprogress
date: 2026-12-23
tags: [strategy]
---

# TCK-20261223-A-FINISHED-GOAL-LEAVES-ITS-BODY-WITH-NO-GOAL-UNTIL-ITS-NEXT-GOAL-PASS

## Title
The goal pass that ends a finished goal chooses no new one, so the body has no goal until its next goal pass

## Status
INPROGRESS

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 5; src 1-150; layers 1

## Request Summary
Split by rpg-planner from TCK-20261122-A-RESOLVED-OBJECTIVE-PULLS-A-FLEEING-SUBJECT-BACK-TOWARD-IT (invariant A4, "a resolved goal never blocks"). That ticket stops a finished goal from giving a direction. It does not free the goal slot in time.

Measured (host job q330, head f8a8f1820, output `/mnt/data2/rpg-measure/flight-step0/out_probe2`): in 7 goblin cases a body holding a finished fatigue goal has it completed by the goal pass at tick 19, and that pass adopts nothing. Its twin with no goal adopts one in the same pass.

## Problem
Read, not run: the completion branches of `evaluate_strategic_intent` (hunger, fatigue, career change and others) return at once, so the adoption code below them is not reached. The next pass is one cadence later (20 ticks under the small production profile, inferred).

In 3 more cases (carried load, predator 40 tiles away) the first difference is at tick 1: the body with the finished goal is urgent in the work queue and gets its town walk before the twin's first sweep. Nothing is blocked there. Whether tick 19 differs too in those 3 was not read.

## Scope
1. A pass that ends a goal also chooses the next one, or the body gets a pass on the next tick. The plan compares the two, with the cost in goal passes per tick.
2. The 10 strict xfails of the twin test (`test_a4_a_resolved_objective_gives_no_direction`, goblin seeds 42, 43 and 49).
3. Bible chapter 04, parity, a divergence row.

## Out of Scope
- Which goal is chosen, and any score or threshold.
- The sweep order (TCK-20261223-A-DUE-BODY-CAN-MISS-ITS-GOAL-PASS-BECAUSE-THE-SWEEP-GIVES-ONE-SLOT).

## Acceptance Criteria
- [ ] For each completion branch, a body whose goal ends has its next goal pass within one tick; the test fails on the old code.
- [ ] The 7 slot cases of the twin test pass unedited.
- [ ] The 3 queue cases pass, or rpg-planner rules on them with rpg-designer's reading of A4: they compare when a body is served, not whether a goal blocks it.
- [ ] A body whose just-ended goal is still the best choice does not end and re-adopt it every tick.
- [ ] Docs, divergence and parity updated; hash change disclosed. It changes goal choice for every body, so it is on the trial's risk list.

## Related Tickets
- TCK-20261122-A-RESOLVED-OBJECTIVE-PULLS-A-FLEEING-SUBJECT-BACK-TOWARD-IT
- TCK-20261223-A-DUE-BODY-CAN-MISS-ITS-GOAL-PASS-BECAUSE-THE-SWEEP-GIVES-ONE-SLOT (lands first; it changes the same queue)

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/parity_ledger/strategic_cognition.yaml

## Related Stored Artifacts

## Related Code Areas
- src/systems/strategic_systems/intelligence.py
- src/systems/strategic_systems/work_queue.py

## Assumptions / Open Questions
- Start after the sweep fix is on main, and re-read the 10 cases there first: some may already pass.

## Durable state, lifecycle and clocks
None wanted.

## Approach
Decide in the plan between "end, then choose" in one pass and a wake for the next tick.

## Revert Path
Revert the PR; the xfails return.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
