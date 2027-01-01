---
status: active
layer: strategy
authority: P2
audience: agent
ticket_id: TCK-20270101-A-HUNGRY-BODY-WITH-COIN-STANDS-ALL-NIGHT-AT-A-PLACE-THAT-GIVES-NO-MEAL
phase: open
date: 2027-01-01
tags: []
---

# TCK-20270101-A-HUNGRY-BODY-WITH-COIN-STANDS-ALL-NIGHT-AT-A-PLACE-THAT-GIVES-NO-MEAL

## Title
A hungry body with coin stands all night at a place that gives no meal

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
files 4; src 20-80; layers 2

## Request Summary
A hungry body with coin that knows no inn walks at dusk to the nearest known town building, a shop, and stands there until morning. rpg-designer judged it a real fault on 2027-01-01, with its own ticket, and gives the rule when it is this ticket's turn.

## Scope
1. Show on a trace why the body stays: that it waits for light is read in the source, not seen.
2. Build the rule rpg-designer gives for it.

## Out of Scope
A visit that the place refuses (TCK-20261230-A-REFUSED-VISIT-ENDS-AND-THE-BODY-LOOKS-ELSEWHERE).

## Acceptance Criteria
- [ ] The cause is shown on a trace before the change.
- [ ] rpg-designer's rule is written in the Bible.
- [ ] Real kernel, two kinds: the same start at dusk, and the body does not stand for hours at a place that gives no meal. Control: the same start in the morning.

## Related Tickets
- TCK-20261230-A-REFUSED-VISIT-ENDS-AND-THE-BODY-LOOKS-ELSEWHERE (found on the way; changes the first step of the same search)
- TCK-20261211-A-STARVING-BODY-THAT-KNOWS-NO-FOOD-WIDENS-ITS-SEARCH-AND-MAY-SEARCH-AT-NIGHT (a starving body may search at night; check why it did not help here)
- overlap scan: 2 hits, none duplicate (one is about wild bodies with two needs, one about selling goods)

## Related Docs
docs/mechanics/04_strategic_cognition.md (known places, the food search)

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261230-A-REFUSED-VISIT-ENDS-AND-THE-BODY-LOOKS-ELSEWHERE/investigation.md

## Related Code Areas
`src/ai/goals/opening_steps.py` (the search step and its first target), `src/engine/search_cells.py`

## Assumptions / Open Questions
The waiting for light is read, not seen. The rule is rpg-designer's.

## Durable state, lifecycle and clocks
None expected.

## Problem
Daily run 52855949012, urban_political seed 42, body 19, 284 coin, no food place known. At tick 4,186 (dusk) its food search sends it to the shop at (10,14). It stands there until tick 5,002, about 800 ticks. It sleeps, goes to the guild hall, finds an inn and eats at tick 6,142; its health is down to 63.

## Approach
First the trace, then the rule.

## Revert Path
Revert the pull request.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
