---
status: historical
layer: viewer
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-MAP-STAYS-SMOOTH-ON-A-MUCH-BIGGER-WORLD
phase: done
date: 2027-01-02
tags: [live-map, performance]
---

# TCK-20270102-THE-MAP-STAYS-SMOOTH-ON-A-MUCH-BIGGER-WORLD

## Title
The map stays smooth on a much bigger world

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
All 3 steps are built: creatures and things in view, ground, long records.

- A tick is built once, on one table; the tick before is kept and not built again.
- Only what is in view is placed and drawn: a table from squares of 8x8 tiles to things, and a margin (`view_margin_pixels`).
- Each thing in view is a pooled node that Godot sorts; between two ticks only positions move.

Measured on the seats' host (software rendering, 1280x720), made-up 640x400 world with 800 bodies over 400 ticks, before -> after:

| | before | after |
|---|---|---|
| speed 1, pictures a second | 17-22 | 81-100 |
| speed 16 | 8-10 | 30-32 |
| dragging | 17-23 | 76-92 |
| longest jump | 347 ms | 82 ms |
| memory | 281 MB | 295 MB |

Not met: speed 16 (every frame has new ticks and all bodies move) and a jump under 50 ms (up to 99 ticks of 800 rows are walked from the key). The nightly world is not slower (speed 1: 75-87 -> 108-123). The node count still grows while crossing the map, from ground squares (step 2). Nodes are faster than own drawing at speed 1 and dragging, and about 10-20% slower at speed 16 (own drawing 36-41). Atlas and MultiMeshInstance2D were not measured.

Step 2, the ground:
- Own squares, not `TileMapLayer` (much slower while dragging here, numbers in `docs/viewer/proven_ways.md`).
- Squares are painted on `WorkerThreadPool` by a painter with its own picture library; the frame only hands the texture over. The first picture is still painted at once.
- Above `ground_squares_kept` (96) the furthest squares are let go, never one in or around the view.

Measured on the made-up 640x400 world, software rendering, dragging 40 pixels a frame: zoom 1 longest ground frame 15 ms, none over 16 ms; zoom 2 one frame of 19 ms. A second drag over squares already painted has such frames too (17 ms; on the nightly world up to 71 ms), so they are the host's. A square takes 38-40 ms to paint there, 23 of them border pieces; 11-12 ms on the nightly world. At that drag speed at zoom 1 (about 9000 pixels a second) the painting does not keep up and ground is missing in most frames; at zoom 2 none is missing. Whole viewer with 800 bodies: 79-97 pictures a second at speed 1 and dragging, 34-37 at speed 16, longest frame 30-54 ms at every zoom, also standing; memory while crossing 295-296 MB, level.

HUD, ms added per picture on the nightly record (three runs, middle): speed 1 creature 1.8, world 1.9; speed 16 creature 2.2, world 3.0. Above the 2 ms limit at speed 16; the bars are about 1.2 ms of it, the rest is the open panel (refresh 0.3-0.8 ms a tick). Not repaired.

Step 3, long records:
- The file's bytes are kept once; of a tick or key row only where it lies. Every row is parsed and checked at opening. `rows_at` parses again and keeps 250 ticks; while playing, 32 ticks ahead are read on one worker thread.
- Above 8 MB of text the file is read on a worker thread, with "Reading the record: 40 %". Limit 210 MB.

Made-up 200 MB record (8739 ticks, 800 bodies, 23 KB a row), software rendering; other work on the host moves the numbers by up to half:
- Opening 24-30 s on a quiet host, 44-54 s loaded. Memory 212 MB more after opening, highest 272 MB while opening; about 430 MB with the store full. All rows parsed would be about 4 GB.
- Longest frame while opening: 590-840 ms (1.1-1.5 s loaded), the last one, in which the view is first built; its parts were not measured. Others stay under 250 ms.
- Jump to the end 150-270 ms; longest of 40 jumps 0.5-0.6 s quiet, 0.8-1.1 s loaded.
- Speed 1: 53-102 pictures a second. Speed 16: 15-21 with rows read from the bytes, 19-22 with the same rows already stored (same run). Without read-ahead 13-19 against 20-23.

Nightly record, before -> after: open 441 -> 324 ms; memory of the record 91 -> 8 MB; highest of the program 151 -> 70 MB; playing all ticks 0.07 -> 0.20 ms a tick; longest jump 2.2 -> 23 ms; one body's timeline 75 -> 913 ms; all deaths 1 -> 54 ms.

Not met: on a long record a jump (69 ms in step 2) and speed 16 (34-37 in step 2) are slower. A row takes 3-4 ms to parse and make whole; a jump reads up to 99 rows, twice with the HUD (number alive a day before). Several threads are no faster (99 rows: 344 ms one by one, 374 ms on six). `measure_map.gd big` (rows all kept) gave 16-18 at speed 16 and a 171 ms jump on the host as it was, but speed 1 was also below step 2 (49-57 against 79-97), so no same-conditions comparison was possible.

## Test Summary
Full viewer tests: 174 cases, 0 failures. Pictures of the nightly record at every zoom, and of a made-up record with number plates and the gap line, equal the old drawing to the pixel.

Step 2: full viewer tests 179 cases, 0 failures; new `ground_keeping_test.gd` (painted beside the frames equals painted at once, number kept, come back the same, one screen back paints nothing, a closed world). Pictures of the nightly record at zoom 1, 2, 3, 4 and 6 equal those before step 2 to the pixel.

Step 3: full viewer tests 187 cases, 0 failures; new `long_record_test.gd` (rows from the bytes give the same pictures, store smaller than a key distance, read-ahead, damaged row in the middle, long file that grows, sentence while reading, reading given up and left, wrong long file). One test changed: the size limit in `record_reading_test.gd` is 210 MB, as ruled. `--check` on a long record is not covered by a test.

## Files Changed
- `viewer/core/`: picture_builder.gd, source.gd, derived/action_shown.gd
- `viewer/map/`: cell_table.gd, thing_node.gd, map_text.gd (new); object_layer.gd, map_view.gd, body_places.gd, body_looks.gd
- `viewer/data/map_looks.json`
- `viewer/tools/`: measure_map.gd, compare_pictures.gd (new)
- `viewer/test/`: picture_walk_test.gd, leaving_out_test.gd (new), body_looks_test.gd
- `docs/viewer/`: map.md, proven_ways.md
- Step 2: `viewer/map/ground_painting.gd` (new), map_view.gd; `viewer/data/map_looks.json`; `viewer/tools/measure_ground.gd` (new); `viewer/test/map/ground_keeping_test.gd` (new)
- Step 3: `viewer/core/` record.gd, record_feed.gd, record_reader.gd, source.gd, reading_watch.gd (new); `viewer/map/record_tail.gd`; `viewer/main.gd`; `viewer/tools/` measure_long.gd (new), measure_map.gd; `viewer/test/core/` long_record_test.gd (new), record_reading_test.gd; `docs/viewer/` viewer_core.md, map.md, proven_ways.md

## Completion Summary
Only what is in view is placed and drawn, the ground is painted beside the frames and a record keeps its bytes instead of all rows. A made-up 640x400 world with 800 bodies plays at 81 to 100 pictures a second at speed 1 (17 to 22 before), without a graphics card.

- Known gap: Speed 16 reaches 30 to 32 pictures a second on that world and not 60, and a jump takes up to 82 ms, on a very long record 0.6 s. Accepted for now: speed is not the focus (rpg-private#2 8311329370).
- Known gap: A single long frame of 0.6 to 0.8 s stands at the end of opening a 200 MB record.
