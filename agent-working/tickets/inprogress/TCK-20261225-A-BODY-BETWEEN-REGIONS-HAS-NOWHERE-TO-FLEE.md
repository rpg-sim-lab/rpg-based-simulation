---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261225-A-BODY-BETWEEN-REGIONS-HAS-NOWHERE-TO-FLEE
phase: open
date: 2026-12-25
tags: []
---

# TCK-20261225-A-BODY-BETWEEN-REGIONS-HAS-NOWHERE-TO-FLEE

## Title
A hurt body on ground in no region has nowhere to flee

## Status
INPROGRESS

## Tier
standard

## Type
bug

## Priority
P1

## Route
R2

## Estimate
(files 8; src small; layers 2)

## Request Summary
`retreat_destination` derived a point away from the threats only inside a region; outside every region it went to the home region or nowhere. In the resolved real worlds 44% to 93% of tiles lie in no region (rpg-planner's count), so this is ordinary ground.

## Scope
Outside every region only: away point inside the world extent (full step, nearest open tile within 3, half step), through propose_target, then the home region only when the way there does not oppose the away direction. Ruled by rpg-planner and rpg-designer on 2026-12-25 (a region is a name for land, not a wall).

## Out of Scope
The in-region edge ("pinned at the edge is not really cornered") and the stalemate break outside regions: a separate ticket filed by rpg-planner. A world with no declared region has no extent and is unchanged.

## Acceptance Criteria
- A hurt body in no region, beside a foe, gets farther from it in the real kernel; the same on main's src does not. A body inside a region gets the same point as before.
- A home behind the threat gives no step; the world's corner gives no step; a blocked point gives the nearest open tile.

## Related Tickets
- TCK-20261003-TACTICAL-RETREAT-TARGETS-HARDCODED-WORLD-ORIGIN (divergence 2.66, amended: inside a region contained by it, outside every region contained by the world)

## Related Docs
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261225-A-BODY-BETWEEN-REGIONS-HAS-NOWHERE-TO-FLEE/

## Related Code Areas
- src/engine/tactical_destinations.py

## Assumptions / Open Questions
- Who reads retreat_destination (by reading): the panic retreat, the safety-pressure retreat and the low-health retreat in tactical.py, the avoid flight in tactical_avoid.py and the held-position flight in tactical_hold.py. The scorers do not call it. PR 2's FLEE and KEEP_AWAY chance reads it later through way_out.

## Durable state, lifecycle and clocks
None new.

## Problem
A body between regions with no home stands beside what is hurting it.

## Approach
An open-ground branch in retreat_destination for bodies in no region; the in-region path is untouched.

## Revert Path
Revert the merge commit.

## Implementation Notes
- Merchant scene (`test_held_panic_falls_through`, probe job q588): a wounded merchant in no region beside an inn and a hunter used to eat, because it had no flight point. It now keeps its distance to (41,41), funded or broke, as it would in a region. The test keeps the eating row with every flight point blocked, and gains flee rows inside and outside a region.
- A hurt wolf between regions stood still (probe job q594): its flight point was right, the free-swing rule (ch02, divergence 2.202) withheld the flight because the blow it felt (5) is at least its health (4), and its attack was then refused as `FRIENDLY_FIRE_ILLEGAL` while no held swing applies at full readiness. It had chosen to attack at tick 5. Why the attack was legal then and not later (inferred, by rpg-planner's reading): hostility rests on "hit me recently" (`ATTACKED_RECENTLY_WINDOW_TICKS` = 10), so the staged hit is old by tick 14, while the free-swing rule still counts the same blow; the two disagree on how long a hit lasts. Inside a region the wolf leaves by keeping its distance, which the rule does not cover. Not fixed here; the scored-brain rework deletes the guard. The scenario gives the wolf more health than a blow.

## Test Summary

## Files Changed

## Completion Summary
