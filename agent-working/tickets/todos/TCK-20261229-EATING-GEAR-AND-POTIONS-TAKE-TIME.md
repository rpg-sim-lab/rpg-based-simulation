---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261229-EATING-GEAR-AND-POTIONS-TAKE-TIME
phase: open
date: 2026-12-29
tags: []
---

# TCK-20261229-EATING-GEAR-AND-POTIONS-TAKE-TIME

## Title
Eating, putting on gear and drinking a potion take time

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
A body eats, changes gear or drinks at once today. Each becomes a row of the common action record. Owner: way C and its first numbers #1093 8171370268, the wakes 8171585807, a deal is settled at its end 8173992764.

## Scope
1. The sorts consume and wear; an item's row names the action that uses it.
2. Eating and changing gear no longer need or empty the bar.
3. Hunger never wakes a body from its meal.
4. A body eats at the inn's door for the length of its meal and leaves (rpg-designer, 2027-01-01). The potion's row comes with TCK-20261228-A-HEALING-POTION-HEALS-NOBODY.

## Out of Scope
Trade, work, sleep.

## Acceptance Criteria
- Real kernel, default flags, two kinds or more, judged by the final result, with a control: the effect is there only after the last tick, and a hard hit before it stops the action.
- Every length, price, limit and attribute is a value of the action's row; changing the row alone changes the game, and a wrong value stops the load.
- The PR body has the Watch / Wrong if line, the SimQ coverage line and the design-fit line.
- A very hungry body finishes its meal; a stopped meal leaves the food in the bag.
- All four door tiles of an inn are held for less than 10% of the day in the daily report.

## Related Tickets
- TCK-20261229-EVERY-ACTION-TAKES-TIME-EPIC
- TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING (first)
- TCK-20261101-A-WALKER-WAITS-AT-A-DOOR-TILE-AN-AWAKE-HOLDER-KEEPS (its count and rule first)

## Related Docs
docs/mechanics/01_entity_anatomy.md; docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
The design is the plan of TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING; this ticket gets its own short plan before it starts.

## Related Code Areas
The place for actions built by the first change; the survival, equipment and item systems.

## Assumptions / Open Questions
Where a body stands while eating depends on the count of who holds the door.

## Durable state, lifecycle and clocks
No new saved field: the record of the first change is used as it is. If one is needed, stop and ask the planner.

## Problem
Food, gear and potions act in the tick they are asked for, also in the middle of a fight.

## Approach
Rows and two sorts on the record that exists.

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
