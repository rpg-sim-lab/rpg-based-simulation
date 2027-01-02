---
status: active
layer: economy
authority: P1
audience: agent
ticket_id: TCK-20261229-CRAFT-AND-REPAIR-TAKE-TIME
phase: open
date: 2026-12-29
tags: []
---

# TCK-20261229-CRAFT-AND-REPAIR-TAKE-TIME

## Title
Crafting and repairing take time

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
files 10; src 60-200; layers 3

## Request Summary
Crafting and repairing happen at once today. Each becomes a row of the common action record. Owner: way C and its first numbers #1093 8171370268, the wakes 8171585807, a deal is settled at its end 8173992764.

## Scope
Taken out on 2027-01-01: repair, with its goal, is TCK-20270101-A-BODY-MENDS-ITS-WORN-GEAR and goes first. Craft waits until a body can know a recipe (#1093 8118261397).
1. The sort make; a recipe's row may give its own length.
2. Materials are taken and the thing is made at the end.

## Out of Scope
New recipes, the item's quality from the maker's skill.

## Acceptance Criteria
- Real kernel, default flags, two kinds or more, judged by the final result, with a control: the effect is there only after the last tick, and a hard hit before it stops the action.
- Every length, price, limit and attribute is a value of the action's row; changing the row alone changes the game, and a wrong value stops the load.
- The PR body has the Watch / Wrong if line, the SimQ coverage line and the design-fit line.
- A stopped craft leaves the materials with the body.

## Related Tickets
- TCK-20261229-EVERY-ACTION-TAKES-TIME-EPIC
- TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING (first)
- TCK-20261226-A-BODY-LEARNS-A-RECIPE-AND-CRAFTS-FOR-SALE (first)
- TCK-20270101-A-BODY-MENDS-ITS-WORN-GEAR (first)

## Related Docs
docs/mechanics/03_economic_laws.md

## Related Stored Artifacts
The design is the plan of TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING; this ticket gets its own short plan before it starts.

## Related Code Areas
The place for actions built by the first change; the crafting and repair systems.

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
No new saved field: the record of the first change is used as it is. If one is needed, stop and ask the planner.

## Problem
Making a sword costs no more time than a step.

## Approach
Rows and one sort.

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
