---
status: active
layer: economy
authority: P1
audience: agent
ticket_id: TCK-20261229-TRADE-QUESTS-AND-LESSONS-TAKE-TIME
phase: open
date: 2026-12-29
tags: []
---

# TCK-20261229-TRADE-QUESTS-AND-LESSONS-TAKE-TIME

## Title
Trade, taking a quest and a lesson take time

## Status
OPEN

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 15; src 60-200; layers 3

## Request Summary
Buying, selling, taking a quest and learning happen at once today. Each becomes a row of the common action record. Owner: way C and its first numbers #1093 8171370268, the wakes 8171585807, a deal is settled at its end 8173992764.

## Scope
1. The sorts trade and visit.
2. Goods and price count at the end of the deal: the last loaf may be gone, or the price risen over the buyer's coin; then no deal, and coin and goods stay.
3. (Taken out 2027-01-01: the lesson is TCK-20270101-TEACHER-AND-LEARNER-ARE-BUSY-TOGETHER.)

## Out of Scope
Handing in a quest (own ticket), holding goods back for a buyer, prices.

## Acceptance Criteria
- Real kernel, default flags, two kinds or more, judged by the final result, with a control: the effect is there only after the last tick, and a hard hit before it stops the action.
- Every length, price, limit and attribute is a value of the action's row; changing the row alone changes the game, and a wrong value stops the load.
- The PR body has the Watch / Wrong if line, the SimQ coverage line and the design-fit line.
- Two buyers and one loaf: the one whose deal ends first has it, the other keeps its coin and thinks again.

## Related Tickets
- TCK-20261229-EVERY-ACTION-TAKES-TIME-EPIC
- TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING (first)
- TCK-20261229-A-FINISHED-QUEST-IS-PAID-AT-THE-HALL (after this)
- TCK-20261229-EATING-GEAR-AND-POTIONS-TAKE-TIME (same place in the code: not at the same time)

## Related Docs
docs/mechanics/03_economic_laws.md; docs/simulation/quest_contract.md

## Related Stored Artifacts
The design is the plan of TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING; this ticket gets its own short plan before it starts.

## Related Code Areas
The place for actions built by the first change; the market, quest and training systems.

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
No new saved field: the record of the first change is used as it is. If one is needed, stop and ask the planner.

## Problem
A body does a day's errands in a handful of ticks.

## Approach
Rows and three sorts; the conditions are checked again at the end by the transfer that exists.

## Revert Path
Revert the PR.

## Implementation Notes
Not started.

## Test Summary
Not started.

## Files Changed
None yet.

## Completion Summary
Not started.
