---
ticket_id: TCK-20270102-THE-MAP-SHOWS-THE-GROUND-AND-EVERY-CREATURE
artifact_type: plan
status: active
layer: viewer
authority: P2
audience: agent
date: 2027-01-02
tags: [live-map, rendering]
---

# Plan: the map shows the ground and every creature

Three steps, one worker run and one commit each. Designs: docs/viewer/live_map_design.md (sections 1 to 4), docs/viewer/viewer_wiring_plan.md (sections 1 to 2, 4). It builds on viewer/core (docs/viewer/viewer_core.md).

## Shape
| File | Does | Knows nothing of |
|---|---|---|
| tools/get_art.py | one command: export of the pinned release with names into `viewer/art/export/` (git ignores it), and the ground rules beside it | the map |
| art/art_library.gd `ArtLibrary` | reads manifest and names once; `key_for(prefix, recorded name)`, `picture(key, tile)`; picks the variant; gives a stand-in where there is no picture | bodies, camera |
| art/ground_rules.gd `GroundRules` | the shared rules: variant pick, border pieces of a tile | pictures, screen |
| art/stand_in.gd `StandIn` | small pictures drawn from a data file of pixel rows | everything |
| map/ground_painter.gd `GroundPainter` | one image for a square of 32x32 tiles | bodies |
| map/map_view.gd `MapView` (Node2D) | layers in this order: ground, things on the ground, bodies; is GIVEN a Source and a SharedState | other panels, files |
| map/body_places.gd `BodyPlaces` | pure: from picture, picture before and part of the tick to what is drawn where (bodies outside, numbers on buildings) | nodes |
| map/body_layer.gd, map/object_layer.gd | draw that | the record |
| map/map_camera.gd `MapCamera` | drag, whole zoom steps around the mouse | bodies |
| data/map_looks.json | zoom steps, what each step shows, place kinds held back, smoothing on or off | - |
| data/key_prefixes.json | recorded family to key prefix (`terrain.`, `icon.building.`, `icon.node.`, `icon.marker.`, `icon.entity.`, `figure.`, `icon.action.`, `icon.event.`) | - |
| main.tscn, main.gd | opens the record named on the command line, feeds the clock, sets the window title | how things are drawn |

Rules in every step:
1. The map reads only Source, WorldPicture, FactValue and SharedState. It never reads rows and never changes the clock, except through the keys in main.
2. Names come from the record. No list of kinds in code: a new terrain, building, resource, job or species needs no code, only a picture.
3. Nothing stops the program because a picture, a key or a name is missing. It is drawn as a stand-in, and named once in the output.
4. What can be worked out without drawing is a pure class with tests; nodes stay thin.
5. All sizes, steps and switches stand in data/map_looks.json, each in one place.
6. Each file under about 200 lines.

## Step 1: pictures and the ground
1. `tools/get_art.py`: runs `python -m visual_assets.store export-runtime --catalog-id pilot --release-id rc-0012 --names --out <new folder>` and puts the result in place whole or not at all; copies `visual_assets/ground/ground_rules.json` beside it. The release id is pinned in ONE place, `viewer/art/release.json`. Run twice it gives the same. Add `art/export/` to `viewer/.gitignore`. Test: `tests/tools/test_viewer_get_art.py`.
2. ArtLibrary: refuses a manifest whose `schema_version` it does not know, with a message; then everything is a stand-in. Name rule: lower case, spaces to underscores, prefix, then key, then alias, then stand-in. Pictures are read from the PNG bytes, not through the editor's import.
3. GroundRules by docs/assets/store_contract.md, "Ground rules shared by every client". Tested against `visual_assets/ground/ground_test_values.json` of the repository, every pick and every map. The DECLARED values count; a piece whose picture is missing is left out. x and y are recorded world tiles.
4. GroundPainter: own tile, then the border pieces in order, each with the neighbour's tile in the variant picked for the cell itself. Unknown terrain: a plain grey tile with a clear pattern. No terrain (-1): left empty.
5. Objects: a building 24x24, its bottom centre on the bottom centre of its tile; resources 16x16; a place = the location plate with its marker on it. Place kinds in the list `held_back` (camp, lair; they use the signs for fight and death) and kinds without a picture: the empty plate and the name in small text. An unknown building or resource: a stand-in with its name.
6. `tools/save_picture.gd <record> <tick> <zoom> <tile x> <tile y> <png path>`: draws the map at one tick and saves it. Later steps use it too.

## Step 2: the bodies
1. BodyPlaces. Outside: a body with a position and `lodged_in` not known or null. Inside: counted on its building, a number on the building's lower right corner. Two outside on one tile: one figure and a number.
2. Smoothing: while the clock plays, a body that made an ordinary step (at most one tile each way, tick before not a gap) is drawn between the tile of the tick before and that of the shown tick, by the part of the tick that has passed. Everything else snaps: birth, death, a longer way, entering or leaving a building, the first tick after a gap or a jump. Paused or stepping: exactly the recorded tile. PlayClock gets one method for the part of the tick that has passed.
3. Far: a dot with a dark outline, one neutral colour (colours per people come with the map switch of a later ticket). Middle: the figure `figure.<species>`, else the stand-in. Near: the figure and above its head the job mark `icon.entity.<occupation>`; no occupation, no mark; a job without a picture: a small plate with its first two letters.
4. Stand-ins 16x24: rows of pixels in `data/stand_in_shapes.json` for human, goblin, wolf, spider, undead, small_plant_eater, orc, elf, spirit, told apart in grey by outline; any other species: an upright block with a question mark. They are placeholders, plain and flat, not art. Foot point = bottom centre of the tile; mirrored by the last sideways step.
5. Drawn from back to front by y, then by id; bodies and buildings sorted together, so that nobody in front of a house is hidden by it.
6. A gap: no bodies, and the line of the gap in the middle of the map. A dead body is drawn on its death tick and then is gone.

## Step 3: steering and the program
1. MapCamera: drag with the left or middle button, wheel in whole steps from the list (start: 1, 2, 3, 4, 6), the tile under the mouse stays under it, positions on whole screen pixels so that pixels stay even. It cannot lose the world: a part of it always stays in view. At the start it shows the middle of all bodies in the middle step. After that it never moves by itself.
2. main: `-- --record <path>` opens the file, `.jsonl` or `.jsonl.gz`. No path, a refusal or a problem is a sentence on the screen. Keys from data/keys.json: play and pause, step back and on, faster and slower, start, end, zoom in and out, move. Window title: tick, last tick, speed, playing or paused.
3. A growing file: main reads what is new once a second and feeds it on.
4. Measure: `tools/measure_map.gd`: pictures a second while playing at speed 1 and 16 with at least 100 bodies (rows made up in the script), in all zoom steps, and the time to paint the ground of a real record.
5. `docs/viewer/map.md`, one page: the parts, where each setting is, how to add a picture, a kind or a zoom step. `viewer/README.md`: how to get the art, start the program and save a picture.

## Not in this ticket
Marks for fights and deaths, selection, hover, bars, actions, colours of the peoples, the HUD, a build for other computers.

## If something does not fit
The design wins over this plan on what the watcher sees: write it in the report. Do not change files outside `viewer/`, `docs/viewer/map.md`, `tests/tools/test_viewer_get_art.py` and this ticket.

## Acceptance criteria and where they are met
| Criterion | Step |
|---|---|
| ground equals the shared test values | 1 |
| unknown terrain, building, species visible, program goes on | 1, 2 |
| same bodies on the same tiles as the web page | 2 (the planner compares a tick of a nightly record) |
| three zoom steps looked at | 2, 3 (pictures in the report, looked at by the planner) |
| 60 pictures a second with 100 bodies, or the number | 3 |
