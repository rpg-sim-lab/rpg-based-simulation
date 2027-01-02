---
status: active
layer: viewer
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-MAP-MARKS-FIGHTS-AND-DEATHS-AND-SELECTS-BY-CLICK
phase: inprogress
date: 2027-01-02
tags: [live-map]
---

# TCK-20270102-THE-MAP-MARKS-FIGHTS-AND-DEATHS-AND-SELECTS-BY-CLICK

## Title
The map marks fights and deaths, and a click selects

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
files 8; src 0; layers 1

## Request Summary
From far away the watcher sees where something happens, and can go there.

## Scope
1. Fight and death marks: same size on the screen in every zoom step, different by shape, shown for a few ticks (one number in data).
2. A fight or a death out of view has a mark at the edge of the free area; a click on it goes there.
3. Click on a body or a building opens it in the shared state, without moving the camera; the selection ring follows from that and stays on a dead body. An opened event has its place marked; an opened people has all its members marked thinly, also a building with members inside. Mouse-over shows the same outline more weakly.
4. Far view: a switch colours the map by which peoples live where, with a dot shape or a label as well as the colour; the pair per people is the same in every world, from one table in the core that the HUD's legend reads too (values from viewer-designer); an unknown people gets a grey hollow dot. The web page's rule (colour by rank in the record) is not copied. The on/off state is the core's; until the HUD has the switch, a key turns it.
5. `Go to a place` as a request that the HUD can use later.

## Out of Scope
Cards, news list, following.

## Acceptance Criteria
- On a nightly record every fight and death mark of the record is drawn at the place where the victim or the dead body was on that tick, and none is drawn in a gap.
- Selecting changes the shared selection only; the camera stays.
- The edge mark points at the right place at all four sides and corners.
- The peoples switch is readable in grey.

## Related Tickets
- TCK-20270102-EPIC-A-RECORDED-RUN-CAN-BE-WATCHED-IN-GODOT
- TCK-20270102-THE-MAP-SHOWS-THE-GROUND-AND-EVERY-CREATURE (before this one)

## Related Docs
- docs/viewer/live_map_design.md
- docs/viewer/viewer_wiring_plan.md
- docs/observability/review_record.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20270102-THE-MAP-MARKS-FIGHTS-AND-DEATHS-AND-SELECTS-BY-CLICK/

## Related Code Areas
viewer/ (new); to follow: frontend/src/lib/reviewRecord/, frontend/src/visualAssets/

## Assumptions / Open Questions
Lines marked as proposals in the design may still change after the HUD review; the map reads the shared state only, so a change stays small.

## Durable state, lifecycle and clocks
none: the viewer reads a file and saves nothing of the world.

## Problem
At most two fights hit in one tick on a map of 161 x 106 tiles: without marks a watcher misses nearly all of them.

## Approach
Marks are read from the record's `fight` and `death` rows; nothing is guessed from health.

## Revert Path
Revert the commit. The viewer is a program of its own: no simulation code reads it.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
