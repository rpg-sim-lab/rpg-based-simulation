---
status: active
layer: viewer
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-MAP-SHOWS-THE-GROUND-AND-EVERY-CREATURE
phase: inprogress
date: 2027-01-02
tags: [live-map]
---

# TCK-20270102-THE-MAP-SHOWS-THE-GROUND-AND-EVERY-CREATURE

## Title
The map shows the ground and every creature

## Status
INPROGRESS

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
Step 1 of 3 (pictures and the ground) is built.
- `viewer/tools/get_art.py` with the pin `viewer/art/release.json`; the export lands in `viewer/art/export/` (ignored). The real export of rc-0012 has not been run: the command was refused in the worker run, so nothing has been seen with real pictures or borders.
- Held back places are data (`data/map_looks.json`, `held_back`) and named by key (`icon.marker.enemy_camp`, `icon.marker.boss_arena`), so that the aliases camp and lair are covered.
- A record has no name for a place; its kind is written under the plate.
- Names of things on neighbouring tiles overlap (healer_hut and wood_node in the town).

## Test Summary
- gdUnit4: 76 test cases, 0 failures; the ground rules run on all of `visual_assets/ground/ground_test_values.json`.
- `tests/tools/test_viewer_get_art.py`: 3 passed.
- With the 4-pixel cap of the border masks taken out, `test_a_mask_is_capped_to_the_edge_and_turned_clockwise` fails.

## Files Changed
- `viewer/art/` (release.json, art_library.gd, ground_rules.gd, stand_in.gd)
- `viewer/map/` (ground_painter.gd, map_view.gd, object_places.gd, object_layer.gd)
- `viewer/data/` (map_looks.json, key_prefixes.json, stand_ins.json)
- `viewer/tools/` (get_art.py, save_picture.gd), `viewer/.gitignore`
- `viewer/test/art/`, `viewer/test/map/`, `tests/tools/test_viewer_get_art.py`

## Completion Summary
