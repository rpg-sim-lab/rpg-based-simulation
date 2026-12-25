---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261225-HAZARD-DEATHS-IN-HIGHLAND-TRAVERSE-HARDLY-FELL-AFTER-THE-SLOWER-DRAIN
phase: open
date: 2026-12-25
tags: []
---

# TCK-20261225-HAZARD-DEATHS-IN-HIGHLAND-TRAVERSE-HARDLY-FELL-AFTER-THE-SLOWER-DRAIN

## Title
Hazard deaths in highland_traverse hardly fell after the slower drain: people stay in the draining land until they die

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
files 4; src 1-50; layers 2

## Request Summary
Daily batch 51674504298 on main d1641d699, reported by testing-planner 2026-12-25, against proof run 51570909385 (bfb9d6e15, before #1304).

## Scope
- Trace three hazard deaths of people: where they start, why they are in the draining region, what goal they hold while they drain, and whether a way out existed.
- Decide from that: a start tile in draining land (content), a body that does not weigh the drain (cognition), or a world meant to be deadly (record it).

## Out of Scope
The drain's scale and cadence (#1304). Hazard-aware path and goal scoring as a feature.

## Acceptance Criteria
- [ ] The cause of the traced deaths is named, with the world's people at start and at the end on both seeds.
- [ ] Either a fix with a scenario and a control, or a recorded reason why the deaths are right.

## Related Tickets
- TCK-20261020-ENGAGE-BRACKETING-MOVES-WALK-A-GROUP-INTO-A-HAZARD-CLUSTER

## Related Docs
- docs/mechanics/05_world_evolution.md
- docs/world_rules/space-environment/environment.md

## Related Stored Artifacts

## Related Code Areas
- data/worlds/highland_traverse/
- src/engine/

## Assumptions / Open Questions
One seed on the before side. ENV-08 says settled land and the near edge of the wild carry no standing ambient hazard; check the start tiles against it first.

## Durable state, lifecycle and clocks
None known; the trace decides.

## Problem
Over all worlds hazard deaths on seed 42 fell from 83 to 55 (people 54 to 31), but in highland_traverse only from 18 to 17 (people 13 to 12). They die later, not less: 0 and 1 of 13 people are left at the end of the two seeds.

## Approach
Start with the world's start tiles against ENV-08, then trace.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
