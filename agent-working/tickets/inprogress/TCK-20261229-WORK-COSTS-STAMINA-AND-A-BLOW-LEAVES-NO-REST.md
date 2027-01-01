---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261229-WORK-COSTS-STAMINA-AND-A-BLOW-LEAVES-NO-REST
phase: inprogress
date: 2026-12-29
tags: []
---

# TCK-20261229-WORK-COSTS-STAMINA-AND-A-BLOW-LEAVES-NO-REST

## Title
Work costs stamina, and no stamina comes back during a blow's recovery

## Status
IN PROGRESS

## Tier
standard

## Type
feature

## Priority
P2

## Route
R2

## Estimate
files 10; src 20-60; layers 2

## Request Summary
Harvest and work cost no stamina today, and stamina returns between two blows. The last group of the common action record. Owner: way C and its first numbers #1093 8171370268, the wakes 8171585807, a deal is settled at its end 8173992764.

## Scope
1. Heavy harvest and the paid shift cost 0.2 stamina a tick; every other row costs 0.
2. No stamina comes back while the readiness bar is not full: the whole time between two blows or skills. Asked before the rate, so that holding a place does not get round it.
3. The stamina that comes back a tick (2, and 8 at rest) is a value in content.

## Out of Scope
The price of running and of a blow.

## Acceptance Criteria
- Real kernel, default flags, two kinds or more, judged by the final result, with a control: the effect is there only after the last tick, and a hard hit before it stops the action.
- Every length, price, limit and attribute is a value of the action's row; changing the row alone changes the game, and a wrong value stops the load.
- The PR body has the Watch / Wrong if line, the SimQ coverage line and the design-fit line.
- The daily worlds on main show how often bodies rest and what they bring in; the PR body names it in its Watch line (#1093 8024911069: no full-world run before the merge).

## Related Tickets
- TCK-20261229-EVERY-ACTION-TAKES-TIME-EPIC
- TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING (first), and its other groups
- TCK-20261228-RUNNING-COSTS-BREATH

## Related Docs
docs/mechanics/01_entity_anatomy.md; docs/mechanics/02_combat_laws.md

## Related Stored Artifacts
The design is the plan of TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING; this ticket gets its own short plan before it starts.

## Related Code Areas
The stamina count of the tick; the action rows.

## Assumptions / Open Questions
Prices from the owner's page (harvest 0.2 a tick) are first values. Design questions answered by rpg-designer on 2027-01-01 (plan.md). Until eating and gear have left the bar, a body also gets nothing back for some ticks after a meal; accepted.

## Durable state, lifecycle and clocks
No new saved field: the record of the first change is used as it is. If one is needed, stop and ask the planner.

## Problem
Hard work never tires a body, and a long fight tires it too little.

## Approach
Values in rows that exist, and one condition where stamina is counted.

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
