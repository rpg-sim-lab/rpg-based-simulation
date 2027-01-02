---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261229-EVERY-ACTION-TAKES-TIME-EPIC
phase: open
date: 2026-12-29
tags: []
---

# TCK-20261229-EVERY-ACTION-TAKES-TIME-EPIC

## Title
Every action takes time: a body does one thing at a time, and it takes as long as it takes

## Status
EPIC_SCOPED

## Tier
epic

## Type
feature

## Priority
P1

## Request Summary
The owner, 2026-12-29: every action takes ticks, except placing level-up points (#1093 8171168081); a length for each action, the readiness bar for blows and skills only (8171370268); a busy body thinks again only on a real event (8171585807); a deal is settled at its end (8173992764); the swing of a blow (8178806107). He agreed to a second epic beside "Creatures grow and fight in their own way" (#1093 8180056589, in session with rpg-designer: "good, continue, we can create second epic now"). This ticket holds the order, the finish line and what must not be forgotten.

## Scope
In this order, one change at a time:
1. The record itself, with harvest, picking up, looting and paid work: TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING. After the graze change and the memory clean-up.
2. The swing of a blow: TCK-20261229-A-BODY-STANDS-STILL-FOR-ITS-SWING. Directly after 1.
3. Two deliveries: TCK-20270102-CHANGING-GEAR-TAKES-TIME (with the shared table of acts), then eating: TCK-20261229-EATING-GEAR-AND-POTIONS-TAKE-TIME. Its plan first says where a body stands while it eats (inn door).
4. Trade, quests and lessons: TCK-20261229-TRADE-QUESTS-AND-LESSONS-TAKE-TIME.
5. A finished quest is paid at the hall: TCK-20261229-A-FINISHED-QUEST-IS-PAID-AT-THE-HALL.
6. Craft and repair: TCK-20261229-CRAFT-AND-REPAIR-TAKE-TIME.
7. Stamina for work, none back while a body recovers from a blow: TCK-20261229-WORK-COSTS-STAMINA-AND-A-BLOW-LEAVES-NO-REST.

What an attribute shortens comes with the change that brings the action: strength for wood and ore, agility for gear, looting, herbs and potions, intelligence for a lesson. 1% a point above 5, at most a quarter; the swing follows the body's own time between blows.

Decided for later, so that it is not lost:
- The first area spell lands on its chosen place at the end of its cast time; who has left is missed.
- Talking (20 ticks, both bodies busy) comes with the talk feature; charisma may shorten talk and trade.
- Heavy weapons fill the bar more slowly; the longer swing follows by itself.

## Out of Scope
Walking and running, the graze and what attribute points give stay in TCK-20261228-CREATURES-GROW-AND-FIGHT-IN-THEIR-OWN-WAY-EPIC. New actions without a use in the simulation.

## Acceptance Criteria
- No action of a body happens at once any more, except placing level-up points. A test walks through the list of actions and names each one's row.
- The lengths, what shortens them and what wakes a body are changed in data only; a test changes one and the game follows.
- One question answers "is this body busy, and until when", and every reader uses it.
- In one daily run, bodies of at least three kinds start, finish and get stopped in actions; no body stays busy past its last tick, and none starts and stops the same action again and again.
- Hunger deaths, wages and goods brought in are shown before and after. A shift is disclosed and does not block.

## Related Tickets
- TCK-20261228-CREATURES-GROW-AND-FIGHT-IN-THEIR-OWN-WAY-EPIC
- TCK-20261228-ONE-WALKING-CLOCK-FOR-KIND-GROUND-LOAD-AND-WOUNDS
- TCK-20261228-A-HEALING-POTION-HEALS-NOBODY

## Related Docs
docs/core/attributes_and_classes.md; docs/plans/systemic_world/character_building_design.md

## Related Stored Artifacts
The page on how long every action takes (rpg-designer, 2026-12-29, sha256 1c452aea) and the plans of 1 and 2.

## Related Code Areas
Scope only.

## Assumptions / Open Questions
- Days get a little shorter for everybody: three meals are 60 of 2,400 ticks.
- A full shift costs about 40 of 100 stamina once 7 is in; a body starts an action only if it can pay for its whole length.
- A bite may land on prey that is 4 to 6 tiles away. Accepted by the owner.
- A stopped shift pays its part but does not count as town upkeep. If towns fall into disrepair, count the part.

## Durable state, lifecycle and clocks
N/A: scope only, no state.

## Problem
Eating, trading, learning and crafting happen at once, so a body can do several things in one moment, and quickness, strength and wits cannot show in them.

## Approach
One change at a time, one PR each, behind the first epic's groundwork. The order of all RPG work is the planner's.

## Revert Path
Not applicable: scope only.

## Implementation Notes
Not started.

## Test Summary
Not started.

## Files Changed
None yet.

## Completion Summary
Not started.
