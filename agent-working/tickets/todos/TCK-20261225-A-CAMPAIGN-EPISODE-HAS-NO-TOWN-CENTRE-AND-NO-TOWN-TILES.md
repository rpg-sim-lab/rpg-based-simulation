---
status: active
layer: world
authority: P1
audience: agent
ticket_id: TCK-20261225-A-CAMPAIGN-EPISODE-HAS-NO-TOWN-CENTRE-AND-NO-TOWN-TILES
phase: open
date: 2026-12-25
tags: [bug, cognition]
---

# TCK-20261225-A-CAMPAIGN-EPISODE-HAS-NO-TOWN-CENTRE-AND-NO-TOWN-TILES

## Title
A campaign episode has no town centre and no town tiles

## Status
OPEN

## Tier
standard

## Type
bug

## Priority
P3

## Route
R2

## Estimate
files 3; src S; layers 1

## Request Summary
Found by the independent review of #1353 (rpg-implementer, 2026-12-25). The campaign orchestrator builds the state of each episode by naming its fields. It passes regions and places but not the town centre and the town tiles, so an episode of a town world runs as a world without a town.

## Scope
1. Both places that build an episode state (the fresh one and the one from carried-over bodies) take the town centre and town tiles from the compiled state.
2. Look for other fields of the compiled state that are left out in the same way, and list them here with a decision for each. Prefer building the episode from the compiled state with replace, so that a new field cannot be forgotten.

## Out of Scope
- Campaign rules, carry-over of knowledge (TCK-20261222-CAMPAIGN-SURVIVORS-AND-MID-RUN-SPAWNS-START-WITH-NO-COMMON-KNOWLEDGE).

## Acceptance Criteria
- An episode of a world with a town has the same town centre and town tiles as that world compiled directly, for both building paths.
- An episode of a world without a town has none.
- A test fails when a field of the compiled state is dropped without being on a written list.

## Related Tickets
- TCK-20261109-STATE-TOWN-CENTER-DEFAULT-IS-A-SENTINEL-A-RETREAT-CAN-AIM-AT (#1353 makes "no town" explicit; before it, these bodies aimed at the map's corner)
- TCK-20261222-CAMPAIGN-SURVIVORS-AND-MID-RUN-SPAWNS-START-WITH-NO-COMMON-KNOWLEDGE

## Related Docs
- docs/mechanics/04_strategic_cognition.md

## Related Stored Artifacts
None.

## Related Code Areas
- src/domains/campaigns/orchestrator.py

## Assumptions / Open Questions
- Read in the source on main b94a7cf0b, not run.

## Durable state, lifecycle and clocks
No new state; two existing fields are carried.

## Problem
After #1353 bodies in a campaign episode get no goal to return to town or retreat to it, although their world has a town.

## Approach
Build the episode state from the compiled state and replace only what the episode changes.

## Revert Path
Revert the PR; no stored data changes.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
