---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20270102-CHANGING-GEAR-TAKES-TIME
phase: inprogress
date: 2027-01-02
tags: []
---

# TCK-20270102-CHANGING-GEAR-TAKES-TIME

## Title
Putting on a weapon or armour takes time, and every act that takes time is listed in one table

## Status
IN_PROGRESS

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
A body changes gear at once today, also in the middle of a fight. A weapon takes 5 ticks to put on and armour 20; the new piece is worn after the last tick, a hard hit stops it and nothing is lost, and it never begins under blows. First of two deliveries cut from TCK-20261229-EATING-GEAR-AND-POTIONS-TAKE-TIME (design review, 2027-01-02). It also builds what eating, potions, trade and the hall need: one table of acts, one staged update, goods counted per target, a typed reason when something is not open. Owner: #1093 8171370268, 8171585807.

## Scope
1. One table of the acts that ask for an action record; the lists that repeat their names are made from it.
2. The running act keeps its head start for every sort, also for a body without a project.
3. The action step holds one staged update, the goods taken from a target in a tick, and a typed reason.
4. Stamina returns during an unpriced action that is no strike; the readiness bar has no part in it. No row's answer changes.
5. The sort `wear`, the rows `put_on_weapon` and `put_on_armour`; changing gear neither needs nor empties the bar.
6. The daily report counts long stands of bodies without needs apart from the others (rpg-designer, 2027-01-02).

## Out of Scope
Eating (the second delivery), potions, trade, work, sleep, the unused progression act EQUIP_ITEM.

## Acceptance Criteria
- Real kernel, default flags, two kinds: the better gear is worn only after the last tick; control: a hard hit before it, the old piece still worn and the new one in the bag.
- Nobody begins to change gear under blows; control: the enemy dead, it does.
- Lengths and the attribute are values of the rows; a wrong value stops the load.
- A running shift, harvest or repair of a body without a project keeps its head start.
- A test lists the stamina answer of every row.
- The PR body has the Watch / Wrong if line, the SimQ coverage line and the design-fit line.

## Related Tickets
- TCK-20261229-EVERY-ACTION-TAKES-TIME-EPIC
- TCK-20270101-A-BODY-MENDS-ITS-WORN-GEAR (first)
- TCK-20261229-EATING-GEAR-AND-POTIONS-TAKE-TIME (after this one)

## Related Docs
docs/mechanics/01_entity_anatomy.md; docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
plan.md of this ticket (design review: fits, with notes that are in the plan).

## Related Code Areas
The place for actions built by the first change; the survival, equipment and item systems.

## Assumptions / Open Questions
None open. Known limit: the question whether blows fall on a body ignores a skill's longer range and a wall between.

## Durable state, lifecycle and clocks
No new saved field: the record of the first change is used as it is. If one is needed, stop and ask the planner.

## Problem
Gear is changed in the tick it is asked for, also in the middle of a fight.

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
