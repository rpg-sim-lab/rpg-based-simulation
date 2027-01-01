---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261228-A-CAREFUL-STEP-OUT-OF-REACH-FOR-ANY-BODY
phase: done
date: 2026-12-28
tags: []
---

# TCK-20261228-A-CAREFUL-STEP-OUT-OF-REACH-FOR-ANY-BODY

## Title
Any body may leave an enemy's reach with a careful step

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R3

## Estimate
files 14; src 100-250; layers 3

## Request Summary
Part 4a of the milestone page "Creatures grow and fight in their own way", approved by the owner on 2026-12-28 (#1093 8142743587). Design v6, M1, rule 1 of "How a body moves and fights".

## Scope
1. Leaving an enemy's reach gives him one free blow, as today. A careful step avoids it, takes twice as long and costs 8 stamina.
2. Anybody may choose it, only when somebody could really hit; careful or quick is weighed by risk, in the scored brain.
3. The free retreat of the timid goes. The style number keeps one reader, the fixed kiting distance, until bows come (M5).
4. A body that backs off keeps its course until its next decision; today it turns back to the enemy on the next tick.
5. Cost, time and when it is offered stand in one data row.

## Out of Scope
Running, the walking clock, bows, guard and charge.

## Acceptance Criteria
- A hurt body beside its enemy gets away on open ground; in a corner it does not; the event names the careful step.
- Circling stays free; enemies never swap places.
- Real kernel, default flags, two kinds or more, a final result and a control.
- Its first values stand in data, conditions included; a row picks conditions the code knows by name and holds no formula (#1093 8142474941).
- Its content covers every kind in the daily worlds, or one line says why a kind has none.
- The PR body has the Watch / Wrong if line and the SimQ coverage line; the daily batch after it is read.

## Related Tickets
- TCK-20261101-A-RETREAT-WALKS-TOWARD-THE-THREAT
- TCK-20261130-A-BODY-FLEEING-ONE-HOSTILE-DOES-NOT-COUNT-A-STILL-ONE-WHEN-CHOOSING-ITS-DIRECTION
- TCK-20261225-A-BODY-THAT-NEVER-LEFT-ITS-TILE-PAYS-FREE-SWINGS
- TCK-20261006-SEEK-COVER-LIVE-TRACKED-TOWARD-ITS-THREAT-LATENT-TRIGGER
- TCK-20261222-A-NEED-WALK-WEIGHS-A-KNOWN-DANGER-ON-ITS-ROUTE (compare at the plan)

## Related Docs
docs/plans/systemic_world/character_building_design.md; docs/mechanics/02_combat_laws.md

## Related Stored Artifacts
None yet.

## Related Code Areas
src/engine/decision; src/engine/tactical.py; the free-blow rule

## Assumptions / Open Questions
The same-side count goes first, because this asks "can someone hit me?".

## Durable state, lifecycle and clocks
If the course is kept between ticks it needs a typed field, or reuses the walk target: decide at the plan.

## Problem
A hurt body cannot really leave: it steps back, then turns to the enemy again.

## Approach
One option among the fight's moves; no reflex beside the brain.

## Revert Path
Revert the PR; its rows and its code go together.

## Implementation Notes
Not started.

## Test Summary
Not started.

## Files Changed
None yet.

## Completion Summary
Not started.

Closed without code on 2026-12-29: the owner removed the free blow (#1093 8178325408), so there is nothing a careful step would avoid. The end of the timid body's free retreat goes with TCK-20261229-LEAVING-A-FIGHT-IS-AN-ORDINARY-STEP; keeping the course goes to TCK-20261229-A-BODY-THAT-BACKS-OFF-KEEPS-ITS-COURSE.
