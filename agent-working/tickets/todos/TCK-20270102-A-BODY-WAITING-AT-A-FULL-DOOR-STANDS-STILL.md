---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20270102-A-BODY-WAITING-AT-A-FULL-DOOR-STANDS-STILL
phase: open
date: 2027-01-02
tags: []
---

# TCK-20270102-A-BODY-WAITING-AT-A-FULL-DOOR-STANDS-STILL

## Title
A body that waits at a full door stands still

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Request Summary
In a crowd at a door, bodies step back and forth between two tiles instead of waiting. Counted by rpg-designer on the daily run 53211483095 (from its records, executed): 99 such stretches at 9 places, 61 bodies; 83 beside a building (inn 65, blacksmith 16, shop 2); each with at least 3 others within 3 tiles, middle value 10; goals mostly hunger (52) and fatigue (23).

Example: urban_political, seed 43, body 24, ticks 6785 to 6835, hungry, bound for the inn at (31,40), moves between (30,41) and (30,42) with 9 others around; its target is dropped and taken again about every 30 ticks.

## Scope
1. Trace first, on that example: which rule writes each of the steps. Two candidates, read in the code only: the sidestep of a refused step, which has no "stand and wait" answer for a place held by others, and the 30 ticks, which equal the usual wait after which the body looks at the place again.
2. The rule (rpg-designer, 2027-01-02): a body that waits for a place beside a full building stands still, or goes elsewhere by the existing rule. It does not swap tiles. One rule for every door, no case for the inn.
3. Say how many of the 61 bodies miss a meal or a sleep because of it.

## Out of Scope
- An order among those who wait (TCK-20261124-A-CROWDED-PLACE-HAS-A-REAL-QUEUE).
- How long a body waits before it goes elsewhere.

## Acceptance Criteria
- Real kernel, two kinds or more, a full building with more takers than room: no body alternates between two tiles while it waits, and every body that can be served is served. Control: without the change the same crowd alternates.
- A body whose way is blocked by something that is no waiting crowd still goes round it.
- The daily count of such stretches falls, named in the PR's Watch line.

## Related Tickets
- TCK-20261021-A-CROWDED-SERVICE-DOOR-BLOCKS-A-STARVING-SUBJECT (closed; this may be what is left of it)
- TCK-20261124-A-CROWDED-PLACE-HAS-A-REAL-QUEUE
- TCK-20261223-BODIES-STANDING-ROUND-A-GUILD-DOOR-KEEP-OTHERS-FROM-FINISHING-THEIR-VISIT

## Related Docs
docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
None yet.

## Related Code Areas
the congestion steps of movement, the occupied wait, the decision to wait or go elsewhere

## Assumptions / Open Questions
- Order: milestone "creatures look after themselves", after the running rest and hunger work, by whichever seat then works on walking. It does not wait for the real queue.
