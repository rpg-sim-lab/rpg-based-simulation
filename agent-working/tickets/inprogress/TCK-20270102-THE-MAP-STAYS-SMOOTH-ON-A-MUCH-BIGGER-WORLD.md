---
status: active
layer: viewer
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-MAP-STAYS-SMOOTH-ON-A-MUCH-BIGGER-WORLD
phase: inprogress
date: 2027-01-02
tags: [live-map, performance]
---

# TCK-20270102-THE-MAP-STAYS-SMOOTH-ON-A-MUCH-BIGGER-WORLD

## Title
The map stays smooth on a much bigger world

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
files 10; src 0; layers 1

## Request Summary
A bigger map with biomes comes after RPG milestone 1 (rpg-private#2 8306991428). About 640x400 tiles are expected, not decided. The viewer already takes the size from the record; it is too slow there.

## Scope
1. Only what is on the screen costs time each frame: bodies, buildings, resources and names outside the view are neither placed nor drawn.
2. What a body looks like is worked out when the tick or the zoom changes; between two ticks only its position moves.
3. At high speed a picture is built with work in line with what changed, not with all bodies for each tick passed over.
4. Ground squares far from the view are let go again; their number has a limit in the settings.
5. Long records of big worlds: reading in parts instead of refusing above 60 MB (`RecordReader.MAX_PLAIN_BYTES`). The recorder ends a file at 200 MB; that is what must open.
6. Before own code is made faster: Godot's ways are measured on the same made-up world (one picture atlas, MultiMeshInstance2D, TileMapLayer with larger blocks) and the faster, simpler one is taken (docs/viewer/proven_ways.md, rpg-private#2 8308762646). The result goes into that page.

## Out of Scope
A small overview map, new zoom steps, the world itself.

## Acceptance Criteria
- A made-up record of 640x400 tiles with 800 moving bodies, measured with `viewer/tools/measure_map.gd own`, before and after: 60 pictures a second at speed 1 and 16 and while dragging on the seats' host, or the measured number with its cause.
- Every picture equals the one drawn without leaving anything out (tests on the edge of the view, with figures that reach into it from outside).
- The small world is not slower than before.
- Memory stays level while the view crosses the whole big map.

## Related Tickets
- TCK-20270102-EPIC-A-RECORDED-RUN-CAN-BE-WATCHED-IN-GODOT
- TCK-20270102-THE-MAP-SHOWS-THE-GROUND-AND-EVERY-CREATURE (before this one)
- TCK-20270102-THE-VIEWER-RUNS-ON-A-NORMAL-COMPUTER

## Related Docs
- docs/viewer/map.md
- docs/viewer/viewer_wiring_plan.md (section 8)
- docs/observability/review_record.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20270102-THE-MAP-STAYS-SMOOTH-ON-A-MUCH-BIGGER-WORLD/ (investigation, plan, test_plan)

## Related Code Areas
viewer/map/, viewer/core/picture_builder.gd, viewer/core/record_reader.gd

## Assumptions / Open Questions
800 bodies is the planner's guess (the small world has up to 69 bodies on a fifteenth of the area). Opened by the owner with the rest of the epic (rpg-private#2 8308283125).

## Durable state, lifecycle and clocks
none: the viewer reads a file and saves nothing of the world.

## Problem
Measured 2027-01-02 on the seats' host (software rendering) with such a record of 400 ticks, 300 bodies moving each tick: it opens (749 ms, 103 MB) and shows right, but plays at 15 to 16 pictures a second, 16 to 19 while dragging, 6 at speed 16. Building one tick costs 9 ms; the longest jump 219 ms. Equal at every zoom step: the cost is all the bodies, not the ones in view.

## Approach
Leave out by tile area; what is in view is a pooled scene per thing, sorted by Godot; ticks are built once and parsed when asked for.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
