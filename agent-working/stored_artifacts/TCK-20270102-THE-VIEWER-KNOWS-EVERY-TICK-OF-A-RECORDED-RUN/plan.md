---
ticket_id: TCK-20270102-THE-VIEWER-KNOWS-EVERY-TICK-OF-A-RECORDED-RUN
artifact_type: plan
status: active
layer: viewer
authority: P2
audience: agent
date: 2027-01-02
tags: [architecture, rendering]
---

# Plan: the viewer knows every tick of a recorded run

Three steps, one worker run and one commit each. No drawing in this ticket. Designs: docs/viewer/live_map_design.md (section 4), docs/viewer/hud_design.md (section 5, F1 to F3), docs/viewer/viewer_wiring_plan.md (sections 1, 1a, 2).

## Shape (all in viewer/core, typed GDScript, no autoload, no node needed)
| File | Class | Does | Knows nothing of |
|---|---|---|---|
| record_reader.gd | RecordReader | bytes to rows; header check; whole numbers; counts bad lines | ticks played, screen |
| record.gd | RunRecord | header, kinds, peoples, marks, key and tick rows by tick, gaps, problems; `append(bytes)` for a file that grows | clock |
| world_picture.gd | WorldPicture | all bodies and their fields at ONE tick, the marks of the tick, static world, `is_gap` | where it came from |
| picture_builder.gd | PictureBuilder | picture of tick t: from the last one when t is the next tick, else from the key before it | screen |
| clock.gd | PlayClock | play, pause, step, speed, jump, now; turns real time into ticks; signal `tick_changed` | record content |
| shared_state.gd | SharedState | list of opened things, back list, filters; signals; the map's selection worked out from it | panels, map |
| thing.gd | Thing | the pair (kind, id), equal by value | everything |
| source.gd | Source | ONE opened run: its record, builder, clock and derived values; `value(thing, name, tick)` | other sources |
| fact_value.gd | FactValue | a value with its status: known, not recorded (later: believed, by whom, since when) | drawing |
| derived/*.gd | Fights, Moments, Deaths, Changes, ActionShown | the named values that must be worked out | drawing |
| data/keys.json | - | one list of keys for map and HUD | - |

Rules that hold in every step:
1. A panel or the map will be GIVEN a source and a thing. So nothing in the core is global: no autoload, no static store. Two sources live beside each other in a test.
2. Everything that reads goes through WorldPicture and FactValue; raw rows never leave RunRecord.
3. A field the code does not know stays readable by name (`value` returns it as known); a field that is not there is `not recorded`, never 0 or empty. New record fields then cost no core code.
4. Nothing is invented: in a gap the picture says gap; no value is carried across it.
5. File and class names say what they do. No ticket or step numbers in names.
6. Each file under about 200 lines; functions short; every function typed.

## Step 1: read a record and give any tick
1. `viewer/project.godot` (name, 1280x720, Compatibility renderer, gdUnit4 on), `viewer/.gitignore` (`.godot/`, `reports/`), `viewer/README.md` (engine version and checksum, how to run the tests, in ten lines). `viewer/addons/gdUnit4` is already on the branch: do not change it.
2. RecordReader and RunRecord by the rules of `record.ts`: first line a header, else a message; `schema` other than 1 refused with its number; a footer-only file refused; unreadable lines counted, not fatal; cut last line accepted; `seq` or tick missing makes the state stale until the next key; a body is dropped after its death tick and after `gone`; a body absent from a key is gone; the same `problems` texts. Reads `.jsonl` and `.jsonl.gz`. Above 60 MB plain it refuses with a message; the number stands in one place.
3. WorldPicture and PictureBuilder as above. Static world: terrain as a flat array of name indexes, names, buildings, nodes, places.
4. Tests in `viewer/test/core/`: see test_plan.md, part 1.

## Step 2: clock, shared state, sources
1. PlayClock: real time in, ticks out; speeds 1, 2, 4, 8, 16 from one list; speed 1 = ticks per second from one setting; never passes the last tick; `now` = last tick of the record; a closed record pauses at its end, a growing one waits there. A jump into a gap stays on that tick and the picture says gap.
2. Thing, SharedState: `open(thing)`, `close()`, `back()`, filters by name. The list holds one thing today; the code must not assume it. Back restores the thing and its tick. `map_selection()` gives the opened creature or building, else nothing. A change is told once by a signal, and nothing is told when nothing changed.
3. Source and FactValue. RunRecord.append: the same file fed in pieces, cut anywhere (also inside a line), gives the same record as read at once.
4. Tests: test_plan.md, part 2.

## Step 3: what must be worked out
1. Fights (pair, first and last tick, hits, damage per side, cut by a gap; three quiet ticks end a fight) and Moments with the timeline text, by `timeline.ts`. The five shared timelines come out line for line.
2. Deaths (who, cause, killer or none, place, tick), Changes (number alive per people now and one day before; a day's ticks from the header when it has them, else a setting), each as a named value of Source.
3. ActionShown: what the map and the HUD show as the action of a body: running; or finished and still shown for the real time of one setting (0.5 s) while the clock plays; a new action or death replaces it at once; paused or stepping gives exactly the tick. Today's records have no action field: tested with invented rows of the agreed form (`action`, `target`, `since_tick`, `until_tick`, `what`).
4. `data/keys.json`; a `tools/measure_open.gd` that prints time and memory for a given record.
5. `docs/viewer/viewer_core.md`: one page, what each class promises, for the seats of map and HUD.
6. Tests: test_plan.md, part 3.

## Not in this ticket
Drawing, panels, sprites, the server, CI for the viewer (the planner adds the job when the tests stand).

## If something does not fit
A rule of the record that the web reader and the document tell differently: follow the shared expected results, write it in the report. Do not change files outside `viewer/`, `docs/viewer/` and this ticket.

## Acceptance criteria and where they are met
| Criterion | Step |
|---|---|
| shared timelines equal | 3 |
| every tick in order equals the same tick by a jump | 1 |
| closed and growing file give the same picture | 2 |
| two sources beside each other | 2 |
| hole, size cap, no footer, wrong schema | 1 |
| opens in under 5 s, memory written down | 3 |
