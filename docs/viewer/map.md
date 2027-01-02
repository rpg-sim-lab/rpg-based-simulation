---
status: active
layer: architecture
authority: P2
audience: agent
date: 2027-01-02
tags: [architecture, rendering]
---

# The viewer's map

What the watcher sees is decided in `docs/viewer/live_map_design.md`; what the map is built on in `docs/viewer/viewer_core.md`. Starting the program: `viewer/README.md`.

## Parts (`viewer/`)
| File | Does |
|---|---|
| `main.tscn`, `main.gd` | opens a record (command line, file window, dropped file), feeds the clock, turns mouse and keys into calls, writes the window title and the sentences on the screen |
| `start/` | the command line words; what lies beside the built program and where the pictures are; the button and the file window; source, map, camera and HUD of one record; the check of the build |
| `hud/` | the panels over the map, from the lists in `hud/lists/` (`docs/viewer/hud_design.md`): the opened thing, the number alive, the time bar. A panel takes the mouse from the map; no control takes the keys |
| `map/record_tail.gd` | opens a file and reads what is added to it, once a second; a `.gz` file does not grow. A file above 8 MB of text is read on a worker thread: "Reading the record: 40 %" stands where the sentences stand, what was shown stays until the new record is ready, and another file gives the reading up |
| `map/map_view.gd` | the map of one source: ground, things on the ground, bodies |
| `map/map_camera.gd` | drag, whole zoom steps around a point; always keeps a part of the world in view |
| `map/ground_painter.gd` | one image for 32x32 tiles |
| `map/ground_painting.gd` | paints one square at a time beside the frames (`WorkerThreadPool`), those in view first; until it is there the ground is empty. Far squares are let go |
| `map/object_places.gd`, `map/body_places.gd` | what stands where; no nodes. The bodies are gone through once a tick, all of them |
| `map/cell_table.gd` | which things lie near a square of the map, to leave out what is not near the view |
| `map/body_looks.gd` | what a body looks like at a zoom step |
| `map/object_layer.gd`, `map/thing_node.gd`, `map/map_text.gd` | a node from a pool for each thing near the view, its pictures and texts; Godot sorts them from back to front. Between two ticks only the places of the bodies move |
| `core/derived/shown_marks.gd`, `map/mark_layer.gd` | which fights and deaths show at a tick; their pictures above everything else on the map but the arrow, one size on the screen at every zoom step: in the far step in the middle of the tile; from the middle step on a fight mark above the head of the figure there, a death mark on its tile, lower end on the foot line |
| `map/opened_arrow.gd` | a white arrow with a dark edge that points down at the opened creature outside (not the one under the mouse), above its head and the marks, one size on the screen at every zoom step |
| `map/edge_places.gd`, `map/edge_marks.gd` | for a fight or death out of the free area: a button at its edge, on the line from the middle to the place, with an arrow; marks that would overlap are joined and numbered. The mouse over a button says what happened and when (`Hud.mark_text`). A click asks `SharedState.go_to`; `main.gd` moves the camera, zoom, selection and clock stay |
| `map/map_pick.gd` | what lies under a point: bodies before buildings, the front one as drawn first, by a picture's rectangle of at least `click_pixels`. A click opens it (a drag, a press on a panel and a click on the ground do not); the mouse over it shows the same outline weaker. Selecting changes `SharedState` only, the camera stays |
| `map/opened_places.gd`, `map/opened_layer.gd` | where the opened thing is, and its outline on the ground: a ring at a creature's feet (kept at its last tile when it dies or leaves), corners around a building or an event's tile |
| `map/member_line.gd` | of an opened people, a line in its colour at the feet of every member and under every building with members inside; all in one `MultiMesh`, under the figures |
| `core/peoples_looks.gd` | the colour and dot shape of each people and the dots made from its pixel rows, once per colour and shape |
| `art/` | the pictures of the export, the ground rules, stand-ins |

## Which peoples live where
The switch is the filter `peoples` of `SharedState`, off at the start; the key P and the switch on the HUD's page of the peoples turn it (`docs/viewer/hud.md`).

| Step | Off | On |
|---|---|---|
| far | every body the plain grey dot | every body the dot of its people |
| middle, near | no dot | the dot beside the feet, right of the figure (right of the number on a shared tile) |
| all | building: its number | the number and the dot of the people most numerous inside; of equal numbers the first by id |

A people that is not in the table, or that the record does not tell, has the grey hollow dot. A dot is drawn one screen pixel for a pixel of its rows, twice that from `dot_double_from_zoom`; from there a figure's dot lies at its lower right corner and overlaps it a little.

Names of places lie under the figures.

## Settings
| What | Where |
|---|---|
| zoom steps, start step, far and near steps | `data/map_looks.json`: `zoom_steps`, `start_zoom`, `far_up_to_zoom`, `near_from_zoom` |
| smoothing of steps; no job mark under another body | `smoothing`, `hide_covering_marks` |
| drag threshold, move speed of the keys, world kept in view | `drag_from_pixels`, `move_pixels_per_second`, `keep_in_view_pixels` |
| places shown without their picture | `held_back` |
| how far outside the view things are still shown; larger than any picture with its mark and name | `view_margin_pixels` |
| painted squares of ground kept (about 1 MB each); those in and around the view are always kept | `ground_squares_kept` |
| ticks a fight mark and a death mark stand; screen pixels for a pixel of their picture | `fight_mark_ticks`, `death_mark_ticks`, `mark_screen_scale` |
| seconds of playing at the clock's speed a mark stands at least (more ticks at higher speed, also while paused); screen pixels between a head and its mark or arrow; how high a figure is where none stands | `mark_least_seconds`, `mark_gap_pixels`, `figure_pixels` |
| edge marks: distance from the free area's edge, most shown | `edge_margin_pixels`, `edge_marks_most` |
| smallest side a click finds; width of an outline or member line and of its dark edge; strength under the mouse | `click_pixels`, `opened_line_pixels`, `opened_edge_pixels`, `hover_strength` |
| colour and shape of each people, the unknown and the plain dot | `core/data/peoples_looks.json`, read by `core/peoples_looks.gd` |
| zoom step from which a dot beside a figure or building is twice as large; screen pixels such a dot overlaps its figure | `dot_double_from_zoom`, `dot_overlap_screen_pixels` |
| width and height of the arrow over the opened creature | `opened_arrow_pixels` |
| keys | `core/data/keys.json` |
| recorded family to picture key | `data/key_prefixes.json` |
| stand-in shapes | `data/stand_ins.json`, `data/stand_in_shapes.json` |
| pinned release of the pictures | `art/release.json` |

## Adding
- **A kind** (terrain, building, resource, place, species, job): no code. The name comes from the record; without a picture it is a stand-in.
- **A picture**: release it in the asset store under the key `<prefix><name>` (lower case, underscores), pin the release in `art/release.json`, run `tools/get_art.py`.
- **A zoom step**: a whole number in `zoom_steps`, in order.

## Tools
- `tools/save_picture.gd`: the map of one tick as a PNG; with a window size or things to open (`docs/viewer/hud.md`), with the HUD; `peoples` turns the switch on, `grey` saves without colour.
- `tools/measure_map.gd`: pictures a second, longest frame, time to paint the ground; with 150 made-up bodies, or with `own` the record's; with `big <width> <height> <bodies> <ticks>` a made-up world of that size, its longest jump, memory and nodes; with `open` after those, frames with nothing and with a people of about 200 members open.
- `tools/measure_ground.gd`: the ground alone: where the time of a square goes, frames while dragging, memory; `big` or a record.
- `tools/list_marks.gd`: the ticks of a record with fight or death marks and their tiles.
- `tools/list_places.gd`: at one tick of a record, the bodies with a people, the buildings with who is inside, the members of each people.
- `tools/compare_pictures.gd`: how many pixels of two saved pictures differ.
- `tools/play_film.gd`: plays a stretch of a record in the program and quits; with the engine's movie option it is a film (`viewer/README.md`).

## Not there yet
A legend for the peoples switch beside the map, bars over the figures, real figures.
