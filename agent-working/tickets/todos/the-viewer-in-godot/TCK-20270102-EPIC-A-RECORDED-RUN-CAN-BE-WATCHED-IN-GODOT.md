---
status: active
layer: viewer
authority: P1
audience: agent
ticket_id: TCK-20270102-EPIC-A-RECORDED-RUN-CAN-BE-WATCHED-IN-GODOT
phase: open
date: 2027-01-02
tags: [live-map]
---

# TCK-20270102-EPIC-A-RECORDED-RUN-CAN-BE-WATCHED-IN-GODOT

## Title
A recorded run can be watched in Godot: live map and HUD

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
The first version of the viewer: the live map (rpg-private#2 8301668278) and the HUD (rpg-private#2 8303506388), as approved, with the readiness bar and the running action (rpg-private#2 8302590604). Step 1 of the wiring plan: a finished run is played back. Building starts only on the owner's word.

## Scope
Map: TCK-20270102-THE-VIEWER-KNOWS-EVERY-TICK-OF-A-RECORDED-RUN, TCK-20270102-THE-MAP-SHOWS-THE-GROUND-AND-EVERY-CREATURE, TCK-20270102-THE-MAP-MARKS-FIGHTS-AND-DEATHS-AND-SELECTS-BY-CLICK, TCK-20270102-THE-MAP-SHOWS-WHAT-A-CREATURE-IS-DOING.
HUD: TCK-20270102-THE-HUD-SHOWS-ONE-CREATURE-FROM-LISTS, TCK-20270102-THE-HUD-TELLS-WHAT-HAPPENED-AND-LEADS-BACK, TCK-20270102-THE-HUD-SHOWS-HOW-THE-WORLD-AND-ITS-PEOPLES-DO, TCK-20270102-THE-HUD-SHOWS-EVERYTHING-KNOWN-ABOUT-A-CREATURE.
Both: TCK-20270102-THE-VIEWER-RUNS-ON-A-NORMAL-COMPUTER.
Order: SEQUENCE.md.

## Out of Scope
A live game: the core is ready for a growing file, the connection to the server is a later ticket. Following a creature, an automatic camera, animation, real art.

## Acceptance Criteria
- The owner watches a nightly run from start to end, finds a fight from far away, goes there and sees who strikes whom, with what, and when the next blow can come.
- The owner's five tasks on a recorded run: find the last death and who did it; say what a creature on the map wants; follow from killer to victim and back; find which people loses most; say who of them died.
- It can be extended and changed without a rebuild: the ten proofs of docs/viewer/hud_design.md, section 6, are tests and pass.

## Related Tickets
- TCK-20270102-THE-REVIEW-RECORD-SHOWS-NEEDS-AND-THE-RUNNING-ACTION (rpg side; the running action, readiness and needs wait for it)
- TCK-20270102-THE-REVIEW-RECORD-SHOWS-GEAR-STATS-SKILLS-WOUNDS-AND-STAMINA (rpg side; gear, stats and skills wait for it)
- TCK-20261011-VISUAL-ASSETS-BUILD-EXPORTS-FRAME-ONE-ONLY

## Related Docs
- docs/viewer/live_map_design.md
- docs/viewer/hud_design.md
- docs/viewer/hud_picture_list.md
- docs/viewer/viewer_wiring_plan.md
- docs/observability/review_record.md

## Related Stored Artifacts
none yet

## Related Code Areas
viewer/ (new); to follow: frontend/src/lib/reviewRecord/, frontend/src/visualAssets/

## Assumptions / Open Questions
One commit per ticket, two or three PRs, each of them something the owner can look at.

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
