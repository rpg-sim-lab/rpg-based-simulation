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
| `core/derived/shown_marks.gd`, `map/mark_layer.gd` | which fights and deaths show at a tick; their pictures above everything else on the map, one size on the screen at every zoom step: in the far step in the middle of the tile, from the middle step on above the head of the figure there |
| `map/edge_places.gd`, `map/edge_marks.gd` | for a fight or death out of the free area: a button at its edge, on the line from the middle to the place, with an arrow; marks that would overlap are joined and numbered. A click asks `SharedState.go_to`; `main.gd` moves the camera, zoom, selection and clock stay |
| `art/` | the pictures of the export, the ground rules, stand-ins |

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
| seconds of playing at the clock's speed a mark stands at least (more ticks at higher speed, also while paused); screen pixels between a head and its mark; how high a figure is where none stands | `mark_least_seconds`, `mark_gap_pixels`, `figure_pixels` |
| edge marks: distance from the free area's edge, most shown | `edge_margin_pixels`, `edge_marks_most` |
| keys | `core/data/keys.json` |
| recorded family to picture key | `data/key_prefixes.json` |
| stand-in shapes | `data/stand_ins.json`, `data/stand_in_shapes.json` |
| pinned release of the pictures | `art/release.json` |

## Adding
- **A kind** (terrain, building, resource, place, species, job): no code. The name comes from the record; without a picture it is a stand-in.
- **A picture**: release it in the asset store under the key `<prefix><name>` (lower case, underscores), pin the release in `art/release.json`, run `tools/get_art.py`.
- **A zoom step**: a whole number in `zoom_steps`, in order.

## Tools
- `tools/save_picture.gd`: the map of one tick as a PNG; with a window size or a thing to open, with the HUD.
- `tools/measure_map.gd`: pictures a second, longest frame, time to paint the ground; with 150 made-up bodies, or with `own` the record's; with `big <width> <height> <bodies> <ticks>` a made-up world of that size, its longest jump, memory and nodes.
- `tools/measure_ground.gd`: the ground alone: where the time of a square goes, frames while dragging, memory; `big` or a record.
- `tools/list_marks.gd`: the ticks of a record with fight or death marks and their tiles.
- `tools/compare_pictures.gd`: how many pixels of two saved pictures differ.
- `tools/play_film.gd`: plays a stretch of a record in the program and quits; with the engine's movie option it is a film (`viewer/README.md`).

## Not there yet
Selecting by click, the peoples switch, bars over the figures, real figures.
