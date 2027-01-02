---
status: active
layer: viewer
authority: P1
audience: agent
ticket_id: TCK-20270102-EPIC-THE-LIVE-MAP-IN-GODOT
phase: open
date: 2027-01-02
tags: [live-map]
---

# TCK-20270102-EPIC-THE-LIVE-MAP-IN-GODOT

## Title
The live map in Godot: a recorded run can be watched

## Status
EPIC_SCOPED

## Tier
epic

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files n/a; src 0; layers 1

## Request Summary
The first version of the live map, as approved (rpg-private#2 8301668278), with the readiness bar and the running action (rpg-private#2 8302590604). Step 1 of the wiring plan: a finished run is played back. Building starts only on the owner's word.

## Scope
1. TCK-20270102-THE-VIEWER-KNOWS-EVERY-TICK-OF-A-RECORDED-RUN
2. TCK-20270102-THE-MAP-SHOWS-THE-GROUND-AND-EVERY-CREATURE
3. TCK-20270102-THE-MAP-MARKS-FIGHTS-AND-DEATHS-AND-SELECTS-BY-CLICK
4. TCK-20270102-THE-MAP-SHOWS-WHAT-A-CREATURE-IS-DOING
5. TCK-20270102-THE-VIEWER-RUNS-ON-A-NORMAL-COMPUTER

## Out of Scope
The HUD (own tickets after its design; it joins the same core). A live game: the core is ready for a growing file, the connection to the server is a later ticket. Following a creature, an automatic camera, animation, real art.

## Acceptance Criteria
- The owner watches a nightly run from start to end, finds a fight from far away, goes there and sees who strikes whom, with what, and when the next blow can come.
- The HUD can be added without changing the core or the map.

## Related Tickets
- TCK-20270102-THE-REVIEW-RECORD-SHOWS-NEEDS-AND-THE-RUNNING-ACTION (rpg-planner; child 4 waits for it)
- TCK-20261011-VISUAL-ASSETS-BUILD-EXPORTS-FRAME-ONE-ONLY

## Related Docs
- docs/viewer/live_map_design.md
- docs/viewer/viewer_wiring_plan.md
- docs/observability/review_record.md

## Related Stored Artifacts
none yet

## Related Code Areas
viewer/ (new); to follow: frontend/src/lib/reviewRecord/, frontend/src/visualAssets/

## Assumptions / Open Questions
The batch is one delivery to play: children 1 to 4 in one or two PRs, one commit per ticket.

## Durable state, lifecycle and clocks
none: the viewer reads a file and saves nothing of the world.

## Problem
The simulation has no picture in which a person can follow what happens.

## Approach
One reader, one clock and one world picture; the map draws only that picture.

## Revert Path
Revert the commit. The viewer is a program of its own: no simulation code reads it.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
