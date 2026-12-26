---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261226-NOTHING-WAKES-A-WALKING-BODY-WHEN-A-HOSTILE-CLOSES-IN-ON-IT
phase: open
date: 2026-12-26
tags: []
---

# TCK-20261226-NOTHING-WAKES-A-WALKING-BODY-WHEN-A-HOSTILE-CLOSES-IN-ON-IT

## Title
Nothing wakes a walking body when a hostile closes in on it

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 4; src S; layers 1

## Request Summary
A walking body thinks once in ten ticks. Between two turns a much stronger hostile can come up to it, and the body keeps walking, even past it. Found with the visit scene (job q832, 2026-12-26).

## Scope
- A body whose turn is a walk thinks at once when a hostile it perceives begins to come for it, as a hit or an adjacent hostile wakes it today.
- The same rule for every kind and every reason for the walk. Once per approach, not on every tick of it.

## Out of Scope
- What the body then decides. The danger comparison answers correctly on the turn it gets.
- A foe that is only in view.

## Acceptance Criteria
- [ ] Scene, two kinds: a stronger hostile comes for a walking body; the body answers within two ticks of the first closing step. Control: the same foe walks elsewhere, and the body keeps its pace of thinking.
- [ ] The number of brain turns in a normal world rises only where a foe closes in; the count is in the ticket.

## Related Tickets
- TCK-20261225-A-BODY-CAN-SET-OUT-FOR-A-PLACE-IT-KNOWS-OR-HAS-HEARD-OF

## Related Docs
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- None.

## Related Code Areas
- src/engine/scheduler.py (the wake checks), src/engine/observed_acts.py (closed_the_distance, coming_for)

## Assumptions / Open Questions
- Priority against the actions work is the planner's: this is not a crash and not new. It weighs more once bodies walk further (visit, search, news).
- The engine cost of asking each tick is not measured.

## Durable state, lifecycle and clocks
None expected: the wake reads what the last tick already recorded.

## Problem
Probe, merchant (body 12): the foe came for it from row 10 on the visit and row 9 on a hunger walk. Its thinking turns were rows 8 and 18, so the answer (flight) came at row 18 in both runs. On the hunger walk it was struck on that tick.

## Approach
One more wake beside the existing ones, read from the observed closing step.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
