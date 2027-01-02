---
status: historical
layer: viewer
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-MAP-MARKS-FIGHTS-AND-DEATHS-AND-SELECTS-BY-CLICK
phase: done
date: 2027-01-02
tags: [live-map]
---

# TCK-20270102-THE-MAP-MARKS-FIGHTS-AND-DEATHS-AND-SELECTS-BY-CLICK

## Title
The map marks fights and deaths, and a click selects

## Status
DONE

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
Step 1 of 3 (marks, edge marks, going there). `ShownMarks` (core) answers from (record, tick) and looks back only as long as the longest mark stands; `MarkLayer` and `EdgeMarks` (map) draw; `SharedState.go_to` is answered by `main.gd`.
- Where both of a pair strike on the pair's last tick, both victims get a mark, so that every row is shown.
- `icon.event.fight` and `icon.event.death` are not in release rc-0013: crossed swords and a skull are stand-ins.
- Settings stand at their starting values. At speed 16 a fight mark stands 0.1 s and a death mark 0.25 s of real time; motion was not watched.

Before step 2: marks stand above the head from the middle step on, and for at least `mark_least_seconds` of playing at the clock's speed.

Step 2 of 3 (a click opens, what is open is marked). `MapPick`, `OpenedPlaces`, `OpenedLayer`, `MemberLine` (map); `PeoplesLooks` (core).
- Own search over the drawn pictures instead of `Area2D` (`docs/viewer/proven_ways.md`).
- An event's id is `Vector3i(tile x, tile y, tick)` until the event list ticket decides it.
- A death mark on a tile where a living body stands sat above that body's head (changed in step 3: it lies on its tile). Later it is sorted with the figures by its foot line, so that a figure one tile south stands over it.
- A member line of a back figure can be hidden by the figure in front.
- Not met: with a people of about 200 members open the made-up 640x400 world draws about 14% fewer pictures a second (limit 10%). Tried: a line node each, one shape redrawn with a point list, a child node per figure, one `MultiMesh`. Identical runs differ by about 20% on this host.

Before step 3: `OpenedArrow` above the opened creature outside, over the marks; a death mark lies on its tile from the middle step on.

Step 3 of 3 (which peoples live where). The filter `peoples` of `SharedState`, key P; `PeoplesLooks` makes the dots; `BodyLooks` and `ThingNode` place them.
- A building whose lodged bodies have no recorded people shows the unknown dot.
- A dot beside a figure is drawn at one screen pixel for a pixel at zoom 2. Changed to the designer's word: twice as large from zoom 3, at the figure's lower right corner and overlapping it by `dot_overlap_screen_pixels`; a building's dot doubles from the same zoom. Pictures: `viewer/reports/peoples/corner_zoom{2,3,4}.png`.
- No speed measurement: this host's worker run has no form for one.

## Test Summary
Godot tests, whole viewer: 215 cases, 0 failures. Pictures of the nightly record in `viewer/reports/marks/`, `viewer/reports/opened/` and `viewer/reports/peoples/`. Speed: `tools/measure_map.gd big 640 400 800 400 open`, see above.

## Files Changed
`viewer/`: `core/derived/shown_marks.gd`, `core/shared_state.gd`, `map/{mark_layer,edge_places,edge_marks,map_view,thing_node}.gd`, `main.gd`, `data/{map_looks,stand_ins}.json`, `tools/{save_picture,list_marks}.gd`, `test/core/shown_marks_test.gd`, `test/map/marks_test.gd`. Docs: `docs/viewer/{map,viewer_core}.md`.
Step 2: `core/peoples_looks.gd`, `core/data/peoples_looks.json`, `map/{map_pick,opened_places,opened_layer,member_line,object_layer,map_view,map_camera}.gd`, `main.gd`, `hud/hud.gd`, `data/map_looks.json`, `tools/{measure_map,list_places}.gd`, `test/map/opened_test.gd`, `docs/viewer/map.md`.
Step 3: `core/{peoples_looks,shared_state}.gd`, `core/data/{peoples_looks,keys}.json`, `map/{opened_arrow,mark_layer,map_view,object_layer,thing_node,body_places,body_looks}.gd`, `main.gd`, `data/{map_looks,stand_in_shapes}.json`, `tools/save_picture.gd`, `test/map/{marks,opened,body_looks}_test.gd`, `docs/viewer/{map,viewer_core}.md`.

## Completion Summary
Fights and deaths stand on the map, at its edge when they are outside, a click opens a creature, building or event, and a switch tells the peoples apart by colour and shape.

- Known gap: The marks for fight and death are stand-ins until their pictures are released; the lists name them already.
- Known gap: With a people of 200 members open a made-up big world draws about 14 % fewer pictures a second, where 10 % was the limit (rpg-private#2 8311329370).
