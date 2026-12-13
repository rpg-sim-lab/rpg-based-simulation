---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261213-RECOVER-NEVER-RESTS-AND-NEVER-COMPLETES
phase: open
date: 2026-12-13
tags: []
---

# TCK-20261213-RECOVER-NEVER-RESTS-AND-NEVER-COMPLETES

## Title
A body that goes to recover stands idle when it arrives, and its recover project never completes

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P2

## Route
R2

## Estimate
files 8; src <50; layers 2

## Request Summary
Filed by rpg-planner on 2026-12-13 from lane A's reading during TCK-20261117-RECOVER-SCORER-FALLS-BACK-TO-THE-TOWN-CENTRE-AT-ANY-DISTANCE (read in source, not executed):
- A recover project that reaches its target produces an empty update, at the inn as well as on the body's own tile. It emits no REST and no HOLD: `building_arrival_update` serves only hunger and fatigue, and `rest_in_place_update` (`tactical_rest.py:43`) serves only fatigue.
- The strategic scan has no completion check for recover. The project ends only when another goal outscores it.
- So a hurt body heals at the idle rate (stamina 2 a tick instead of 8 in HOLD; health in about 4 days instead of 2 asleep), and the inn itself gives it nothing. Standing in a town does help: a town tile heals a hurt, non-starving body 1 HP per town pass, with no coin or bed test (`town_resolution.py:25-34`, `:110`).

## Scope
1. Confirm the reading with one real-kernel scene at an inn and one in the open.
2. On arrival a recovering body rests through the same path fatigue uses. Decide whether that rest counts as sleep, since a REST marks the body asleep today.
3. The project completes when health and stamina pass one line. The line and any gap between start and end (so it does not flicker) are held in data.

## Out of Scope
- Where recover sends a body (TCK-20261117).
- Healing rates.

## Acceptance Criteria
- A hurt body at an inn it paid for heals faster than one standing idle in the open.
- The project completes at the line and does not start again at once.
- Sleep measures do not count recover rest as sleep, unless the design says they should.

## Related Tickets
- TCK-20261117-RECOVER-SCORER-FALLS-BACK-TO-THE-TOWN-CENTRE-AT-ANY-DISTANCE
- TCK-20261109-M1-ACTIVITY-PERIOD-AND-HAZARD-TOLERANCE

## Related Docs
- docs/mechanics/04_strategic_cognition.md
- docs/world_rules/life-body/survival-needs.md

## Related Stored Artifacts
- none yet

## Related Code Areas
- src/ai/goals/scorers.py
- src/engine/tactical_rest.py
- src/systems/strategic_systems/intelligence.py

## Assumptions / Open Questions
- Since TCK-20261117 a hurt body the inn refuses (too far, under 10 gold, no bed free) rests where it stands and loses the town tile's healing. Should such a body near a town still go into it? Design question for rpg-designer.
- The adventure route's recover family (`adventure_scorer.py:280-287`) still takes the nearest inn at any distance, else the town centre; bring it under the same rule here.
- Is resting to heal the same act as sleep? rpg-designer rules on this before code.

## Durable state, lifecycle and clocks
The recover project gets an end; no new durable field is expected.

## Problem
Going to recover does nothing once the body arrives, and the goal has no end of its own.

## Approach
Reuse the fatigue rest path on arrival and add a completion line from data.

## Revert Path
Revert the one commit; no data migration.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
