---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261229-A-FINISHED-QUEST-IS-PAID-AT-THE-HALL
phase: open
date: 2026-12-29
tags: []
---

# TCK-20261229-A-FINISHED-QUEST-IS-PAID-AT-THE-HALL

## Title
A finished quest is paid at the hall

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
files 8; src 20-60; layers 2

## Request Summary
Owner: the time of actions page, #1093 8171370268. A quest is paid by itself wherever the body stands. It should walk back to the hall and hand it in, which takes ten ticks.

## Scope
1. A finished quest stays held as waiting for its pay; nothing is paid from afar.
2. The body's brain weighs going back to the hall it knows against its other wishes, with values in data.
3. Handing in is an action of ten ticks at the hall, a row of the common action record. Pay and experience arrive when it ends.
4. A quest whose hall is gone ends, with a record.

## Out of Scope
What a quest pays, new quests, who pays the coin.

## Acceptance Criteria
- Real kernel, default flags, two kinds or more, judged by the final result, with a control: a body that finished its quest far away has its pay only after it came back, and one kept from coming back has none.
- Every new number is content; a wrong one stops the load.
- The change records its event where one is missing; the PR body has the Watch / Wrong if line and the SimQ coverage line.

## Related Tickets
- TCK-20261229-EVERY-ACTION-TAKES-TIME-EPIC
- TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING (first)
- TCK-20261229-TRADE-QUESTS-AND-LESSONS-TAKE-TIME (first)
- TCK-20261227-A-HELD-QUEST-TAKES-NO-PLACE-AMONG-THE-GOALS
- TCK-20261226-GUILD-VISITS-GO-ONLY-TO-A-HALL-THE-BODY-REMEMBERS

## Related Docs
docs/simulation/quest_contract.md; docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
None yet.

## Related Code Areas
src/engine/pipeline_phases/quests.py; the quest systems under src/systems/

## Assumptions / Open Questions
Quests give about a third of all experience today, so slower pay slows growth: measured on one daily world before and after, told in the PR body.

## Durable state, lifecycle and clocks
The quest record's existing waiting-for-pay status; it ends when paid, or when the hall is gone.

## Problem
Pay reaches a body anywhere at once, so nothing brings it back.

## Approach
Use the status that exists; the walk is an ordinary goal.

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
