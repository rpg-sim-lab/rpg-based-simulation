---
status: historical
layer: viewer
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-MAP-SHOWS-THE-GROUND-AND-EVERY-CREATURE
phase: done
date: 2027-01-02
tags: [live-map]
---

# TCK-20270102-THE-MAP-SHOWS-THE-GROUND-AND-EVERY-CREATURE

## Title
The map shows the ground and every creature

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
files 12; src 0; layers 1

## Request Summary
The map of one tick, in three zoom steps, steered by hand.

## Scope
1. Art: one command makes the export of the pinned release into an ignored folder; the key of a picture is built from the recorded name; an unknown name gets a visible stand-in.
2. Ground with its variants and borders, buildings, resources, places. The pictures of camp and lair are not loaded until they are redrawn (they show the signs for fight and death): the empty location plate and the name stand there, by a row in a list.
3. Bodies: far a dot, middle a figure, near the figure with its job mark. Until figures exist, a plain 16x24 stand-in per species, different in shape and readable in grey.
4. A building with bodies inside shows their number. Outside no two bodies share a tile (measured on a nightly run), so nothing is stacked; if a record does have two on one tile, one figure and a number.
5. Drag, wheel zoom in whole steps around the mouse, keys from the shared list; the camera never moves by itself.
6. Ordinary steps are smoothed; birth, death and entering a house snap.
7. Until the HUD exists: play, pause, step and speed by key, with the tick in the window title.

## Out of Scope
Marks, selection, bars, the HUD's time bar, real figures.

## Acceptance Criteria
- A tick of the nightly record, drawn in the virtual screen, is looked at in all three steps and compared with the web review page: same bodies on the same tiles.
- Ground variants and borders equal shared test values that the web map passes too.
- A species without a figure, an unknown building and an unknown terrain are visible and do not stop the program.
- 60 pictures a second with 100 bodies on the seats' host, or the measured number in the ticket.

## Related Tickets
- TCK-20270102-EPIC-A-RECORDED-RUN-CAN-BE-WATCHED-IN-GODOT
- TCK-20270102-THE-VIEWER-KNOWS-EVERY-TICK-OF-A-RECORDED-RUN (before this one)

## Related Docs
- docs/viewer/live_map_design.md
- docs/viewer/viewer_wiring_plan.md
- docs/observability/review_record.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20270102-THE-MAP-SHOWS-THE-GROUND-AND-EVERY-CREATURE/ (investigation, plan, test_plan)

## Related Code Areas
viewer/ (new); to follow: frontend/src/lib/reviewRecord/, frontend/src/visualAssets/

## Assumptions / Open Questions
The shared ground values and the web side of them are asset-planner's ticket TCK-20270102-THE-GROUND-LOOKS-THE-SAME-IN-BOTH-CLIENTS, the alias file is TCK-20270102-THE-EXPORT-CARRIES-NAMES-AND-ALIASES (rules: asset decision D26). Neither holds up the start: until they are there, the map draws the ground without borders and shows a stand-in for an unknown name.

## Durable state, lifecycle and clocks
none: the viewer reads a file and saves nothing of the world.

## Problem
Positions in a file tell nobody what a place looks like.

## Approach
Tile layers for the ground, one batch draw for the bodies; sorted from back to front, so that a head covers the tile behind it.

## Revert Path
Revert the commit. The viewer is a program of its own: no simulation code reads it.

## Implementation Notes
Built in four steps, one worker run each.

Step 1, pictures and the ground:
- `viewer/tools/get_art.py` with the pin `viewer/art/release.json`; the export lands in `viewer/art/export/` (ignored).
- Held back places are data (`data/map_looks.json`, `held_back`) and named by key (`icon.marker.enemy_camp`, `icon.marker.boss_arena`), so that the aliases camp and lair are covered.
- A record has no name for a place; its kind is written under the plate.
- Names of things on neighbouring tiles overlap (healer_hut and wood_node in the town).

Step 2, the bodies:
- `map/body_places.gd` (where), `map/body_looks.gd` (how), drawn together with buildings by `map/object_layer.gd`; stand-in shapes in `data/stand_in_shapes.json`.
- On one foot line a body is drawn in front of a building or resource. In the near step a body with another one or two tiles straight above it gets no job mark (`hide_covering_marks`).

Step 3, steering and the program:
- `main.gd`, `map/map_camera.gd`, `map/record_tail.gd`; one ground square is painted a frame; tiles inside one terrain skip the border rules.
- Keys added to the list: Home, PageUp, PageDown, W, A, S, D.
- Not reached: 60 pictures a second with 100 bodies or more (numbers below).
- A sideways step in a tick skipped at high speed does not turn the figure.

Step 4, high speed and a film:
- `PictureBuilder` steps forward from its last picture when no key row lies between; a late row for any tick from that picture's key to its tick makes it build from the key (`RunRecord.stamps`).
- A gap always ends at a key row, which replaces all bodies, so the pictures would be equal without the key rule; the test of that rule counts the ticks stepped (`PictureBuilder.steps`).
- `tools/play_film.gd` for the engine's movie option (not run with that option here). `tools/measure_map.gd` takes `own` to play the record's own bodies. `MapView.looks` replaces the call of its private reader.

## Test Summary
112 gdUnit4 tests pass (the whole suite of both tickets, run again by the planner); `tests/tools/test_viewer_get_art.py` passes.

`tools/measure_map.gd` on the nightly record (frontier_living_world, seed 43) on this host (software rendering, shared), 1280x720, zoom 1 to 6, pictures a second (longest frame), before and after step 4:

| Bodies, run | speed 1 | dragging | speed 16 |
|---|---|---|---|
| 150 made up, before | 44-59 (30-60 ms) | 45-63 (24-50 ms) | 19-23 (88-99 ms) |
| 150 made up, after, run 1 | 39-51 (43-78 ms) | 43-49 (38-197 ms) | 35-44 (37-45 ms) |
| 150 made up, after, run 2 | 28-36 (44-93 ms) | 33-43 (39-90 ms) | 28-39 (43-61 ms) |
| 150 made up, after, run 3 | 20-35 (61-455 ms) | 31-44 (36-189 ms) | 19-36 (52-292 ms) |
| 55 of the record, before | 65-74 (24-38 ms) | 72-75 (17-33 ms) | 46-50 (40-61 ms) |
| 55 of the record, after | 52-69 (30-287 ms) | 49-69 (33-85 ms) | 51-60 (32-129 ms) |

- The host was loaded in the later runs. Repeated by the planner with the finished code (load average 6): 150 made-up bodies: speed 1 41-53, dragging 47-60, speed 16 37-48; the record's own 55 bodies: 68-93, 75-99, 69-83. Nothing became slower.
- Looked at by the planner: the nightly and the sample record in all three steps, a gap, and a 30-second film. Positions and fields of 65 ticks equal an independent reading in Python; the web page's expected timelines come out the same. The web page itself was not put beside the picture.
- `tools/measure_open.gd`: play all ticks 1870 ms before, 1905 and 1963 ms after; longest jump 13.3 ms before, 97.5 and 13.1 ms after.
- Ground skip of step 3: the same saved view took 19 ms a square before and 14 ms after.
- gdUnit4: 112 test cases, 0 failures; the ground rules run on all of `visual_assets/ground/ground_test_values.json`.
- With the key rule of the forward step taken out, `test_it_steps_forward_only_while_no_key_and_so_no_gap_lies_between` fails (the pictures stay equal); with the late-row check taken out, the growing-record and late-row tests fail.
- `tests/tools/test_viewer_get_art.py`: 3 passed.
- With the 4-pixel cap of the border masks taken out, `test_a_mask_is_capped_to_the_edge_and_turned_clockwise` fails.

## Files Changed
- `viewer/art/` (release.json, art_library.gd, ground_rules.gd, stand_in.gd)
- `viewer/map/` (ground_painter.gd, map_view.gd, object_places.gd, object_layer.gd, body_places.gd, body_looks.gd, map_camera.gd, record_tail.gd)
- `viewer/main.gd`, `viewer/main.tscn`, `viewer/project.godot`, `viewer/README.md`
- `viewer/core/clock.gd` (`part()`), `viewer/core/picture_builder.gd`, `viewer/core/record.gd` (`stamps()`), `viewer/core/data/keys.json`
- `viewer/data/` (map_looks.json, key_prefixes.json, stand_ins.json, stand_in_shapes.json)
- `viewer/tools/` (get_art.py, save_picture.gd, measure_map.gd, play_film.gd), `viewer/.gitignore`
- `viewer/test/art/`, `viewer/test/map/`, `viewer/test/core/clock_test.gd`, `viewer/test/core/picture_forward_test.gd`, `tests/tools/test_viewer_get_art.py`
- `docs/viewer/map.md`, `docs/viewer/viewer_core.md`

## Completion Summary
A recorded run can be watched: ground with variants and borders, buildings, resources, places and every creature, in three zoom steps, dragged, zoomed and played by hand.

- Known gap: 60 pictures a second are reached with the record's own bodies, not with 150 made-up ones (37 to 60, software rendering on a shared host).
- Known gap: figures of creatures are plain stand-ins until art is opened; names without a picture (guild hall, city, hero) show a stand-in with the name.
- Known gap: the name under a place can lie over a body that stands below it.
