---
status: active
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20270102-A-HUNTER-WITH-AN-OLD-SEARCH-WALKS-AWAY-FROM-THE-PREY-IT-JUST-KILLED
phase: open
date: 2027-01-02
tags: []
---

# TCK-20270102-A-HUNTER-WITH-AN-OLD-SEARCH-WALKS-AWAY-FROM-THE-PREY-IT-JUST-KILLED

## Title
A hunter with an old search walks away from the prey it just killed

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 4; src <60; layers 1

## Request Summary
A hungry hunter knows where its blow killed (divergence 2.363), but it does not think of the meal at once. Its next turn to think comes up to ten ticks later, and the first such turn after the kill does not choose the meal; the second does. Until then it goes on with the walk it had before the blow. A spider that had been on a search walked away from its kill for some twenty ticks; the kill, 13 tiles off when it died, was then more than 20 tiles off, which is farther than a hungry body looks for a carcass, and the spider never ate it.

## Scope
1. Say what the first turn after the kill does instead. For the wolf it ends the hunt whose target died (read in the code and the trace); for the spider it is not known (its project was the old search; a turn spent on book-keeping of refused moves is a guess).
2. A hungry body whose own blow just killed decides about the meal before it walks anywhere else.

## Out of Scope
How far a body looks for a carcass it knows. What it does with the rest of the meat.

## Acceptance Criteria
- The scene of the hunter and its kill also eats for the spider that struck from four tiles; today only the other three cases are asked to eat.
- Control: a fed hunter still leaves its kill alone.
- No body is woken on every tick.

## Related Tickets
- TCK-20270101-A-HUNTER-DOES-NOT-GO-TO-THE-PREY-ITS-BLOW-KILLED

## Related Docs
docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
None yet.

## Related Code Areas
The scheduler's wakes, the early exits of the strategic pass, the task a killer is left with after its swing.

## Assumptions / Open Questions
Fits the batch about a hunter from the hunt to being full.

## Durable state, lifecycle and clocks
None planned.

## Problem
Killers lose meals they earned. Spiders are among the kinds that starve most.

## Approach
Not decided. Two candidates: the turn that ends a hunt goes on to choose, or a kill by a hungry body wakes it once.

## Revert Path
Revert the PR.

## Implementation Notes
Traced on the chase branch: wolf killed at tick 16, turn at 25, target set at 35. Spider killed at 32, turn at 39 without a change, next target at 49, by then the carcass was out of reach.

## Test Summary
Not started.

## Files Changed
None yet.

## Completion Summary
Not started.
