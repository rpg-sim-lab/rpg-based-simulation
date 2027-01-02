---
status: historical
layer: viewer
authority: P1
audience: agent
ticket_id: TCK-20270102-THE-VIEWER-KNOWS-EVERY-TICK-OF-A-RECORDED-RUN
phase: done
date: 2027-01-02
tags: [live-map]
---

# TCK-20270102-THE-VIEWER-KNOWS-EVERY-TICK-OF-A-RECORDED-RUN

## Title
The viewer knows every tick of a recorded run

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
The core that map and HUD share: it reads a review record and can say, for any tick, where every body is and what is true of it.

## Scope
1. The Godot project under `viewer/` with the folders of the wiring plan, the pinned engine version and one command that runs its tests without a screen.
2. Reader: all row types, unknown ones ignored, a cut last line and a missing footer accepted, a record with another `schema` refused with a clear message.
3. World picture of one tick: bodies, marks, static world; gaps shown as gaps. Jumping to any tick starts at the key before it, so a jump does not replay the run.
4. Clock: play, pause, step, speed, jump; end of file is `now` for a file that still grows.
5. Shared state, owned by neither map nor HUD: the clock, the LIST of opened things (today always one), the back list, the filters. A thing is a pair (kind, id), unique within one run: creature, event, people, world, building. The map's selection is worked out from it: the opened creature or building, else nothing. Map and HUD ask for a change and are told when it changed.
6. Named values for what must be worked out (who killed whom, a fight from many blows, change in a day), each with its status: known or not recorded; later also believed.
7. One rule for a finished action: while the clock plays it stays visible for a short real time (a setting, start value half a second), marked as over; a new action or the body's death replaces it; paused or stepping gives exactly the tick.
8. One key list (a data file) for both sides.

## Out of Scope
Drawing, panels, reading from the server.

## Acceptance Criteria
- The timelines of `tests/fixtures/review_record/timelines_expected.json` come out the same as on the web page and in the text reader.
- Every tick read in order equals the same tick reached by a jump.
- The same tick from a closed file and from a growing one gives the same picture.
- Two sources (two records) can be open beside each other; nothing in the core assumes that there is only one.
- The records with a hole, a size cap, no footer and a wrong schema behave as the record's document says.
- A nightly record (7200 ticks) opens in under 5 seconds on the seats' host; the memory used is written in the ticket.

## Related Tickets
- TCK-20270102-EPIC-A-RECORDED-RUN-CAN-BE-WATCHED-IN-GODOT

## Related Docs
- docs/viewer/live_map_design.md (section 4)
- docs/viewer/hud_design.md (section 5: F1 to F3)
- docs/viewer/viewer_wiring_plan.md
- docs/observability/review_record.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20270102-THE-VIEWER-KNOWS-EVERY-TICK-OF-A-RECORDED-RUN/

## Related Code Areas
viewer/ (new); to follow: frontend/src/lib/reviewRecord/, frontend/src/visualAssets/

## Assumptions / Open Questions
Opened by the owner (rpg-private#2 8303924550). Language GDScript; tests with gdUnit4 6.2.3, which runs on Godot 4.8 (tried). Three steps, one worker run each (plan.md). Records above 60 MB are refused for now.

## Durable state, lifecycle and clocks
none saved. The opened things, the back list and the filters live as long as the program runs.

## Problem
Map and HUD would each read the file in their own way and disagree.

## Approach
Follow the web page's reader rule by rule; its expected results are the test.

## Revert Path
Revert the commit. The viewer is a program of its own: no simulation code reads it.

## Implementation Notes
Step 1 of 3 (read a record, give any tick) is in `viewer/core`: RecordReader, RunRecord, StaticWorld, WorldPicture, PictureBuilder.
- Every whole float becomes an int in the reader; other floats stay (a recorded target can be `[87.5, 50]`).
- Everything read is read-only, so a picture cannot change the record.
- A tick in a gap, or outside the record, gives a picture with `is_gap` true, no bodies and the marks the file holds for it.
- Messages differ from the web page in one word ("this viewer reads version 1").

Step 2 of 3 (clock, shared state, sources): RecordFeed, PlayClock, Thing, SharedState, Source, FactValue.
- A growing file is fed to `RecordFeed.append`, not to `RunRecord.append` as plan.md said: there is no record before the header line is in. `read_bytes` goes through the same code and then reads the unterminated last line.
- `RunRecord.stamp(tick)` changes with every key, tick or mark row of a tick; `PictureBuilder` does not reuse a picture whose stamp changed.
- `SharedState` is made per source, on its clock. `close()` puts the thing on the back list too.
- `PlayClock.ticks_per_second` starts at 5 (no design names a value).
- Building ids come from the static world; a people's id is a name, so `Thing.id` is a whole number or a String. An event and the world have no values yet.
- Nothing signals that a growing record got more rows for the shown tick; the map or HUD ticket has to. (Done in step 3.)

Step 3 of 3 (what must be worked out): `viewer/core/derived` (fights, moments, timeline, deaths, changes, action shown), reached through `Source.value`; promises in `docs/viewer/viewer_core.md`.
- `Source.picture_changed` tells: the shown tick changed, rows or marks of it arrived, or a finished action stopped being shown.
- Map and HUD call `Source.advance`, not `PlayClock.advance`; only then are finished actions carried.
- The running action is read as one body field `action` holding `{action, target, since_tick, until_tick, what}`. No record has it yet, so the field name is a guess kept in `ActionShown.FIELD`.
- A list (deaths, kills, fights) holds what was recorded; an empty one across a gap is not recorded.
- No record header holds the ticks of a day; the setting is 2400.
- The key names in `core/data/keys.json` are a first proposal.

Step 4: the Viewer workflow on GitHub, and `viewer/` belongs to viewer-planner in the session registry.

## Test Summary
112 gdUnit4 tests pass (the whole suite of both tickets); the shared expected timelines come out line for line.

Step 1: 21 gdUnit tests pass (12 reading, 8 picture, 1 every script loads). With the death-tick drop taken out of `PictureBuilder`, `test_a_body_is_there_on_its_death_tick_and_not_after` and `test_the_picture_holds_what_the_record_says` fail.

Step 2: 43 gdUnit tests pass (22 new: 7 clock, 4 growing record, 11 state and sources). With the stamp check taken out of `PictureBuilder`, `test_a_picture_already_given_is_right_again_when_more_rows_arrive` fails.

Step 3: 60 gdUnit tests pass (17 new: 9 worked-out values, 8 action shown and the signal). The five shared timelines and headings are equal line for line. With the gap rule taken out of `Fights`, `test_a_gap_cuts_a_fight` fails.

Measured with `tools/measure_open.gd` on `/data/vboxuser/review-sample/review_record.jsonl` (2400 ticks, 39 bodies, 0 gaps; seats' host): open 214 ms, record 29 MB, program peak 84 MB, play all ticks 520 ms (0.22 ms a tick), longest jump 11.6 ms, timeline of one body 33 ms, all 8 deaths 1 ms.

The same tool on a nightly record (frontier_living_world, seed 43, 7200 ticks, 69 bodies, 41 deaths), run by the planner: open 507 ms, record 91 MB, program peak 151 MB, play all ticks 1274 ms, longest jump 10.6 ms. All deaths and, on the smaller record, all 63 blows equal an independent count in Python.

Step 4: `tests/tools/test_viewer_workflow.py` (3 passed) checks `.github/workflows/viewer.yml`, which runs the Godot tests when `viewer/` changes; `tests/tools/test_session_viewer_domain.py` checks who owns `viewer/`.

## Files Changed
Step 1: `viewer/project.godot`, `viewer/README.md`, `viewer/core/*`, `viewer/test/core/*`, the `.uid` files beside these scripts.
Step 2, new in `viewer/core/`: `record_feed.gd`, `clock.gd`, `thing.gd`, `shared_state.gd`, `source.gd`, `fact_value.gd`; changed: `record.gd`, `record_reader.gd`, `picture_builder.gd`, `world_picture.gd`. New tests: `clock_test.gd`, `growing_record_test.gd`, `shared_state_test.gd`.
Step 3, new: `viewer/core/derived/*`, `viewer/core/key_list.gd`, `viewer/core/data/keys.json`, `viewer/tools/measure_open.gd`, `docs/viewer/viewer_core.md`, `worked_out_test.gd`, `action_shown_test.gd`; changed: `source.gd`, `record.gd`, `record_feed.gd`, `picture_builder.gd`, `viewer/README.md`.
Step 4: `.github/workflows/viewer.yml`, `registries/session_roles.yaml` and the viewer role cards, `tests/tools/test_viewer_workflow.py`, `tests/tools/test_session_viewer_domain.py`.

## Completion Summary
The core opens a recorded run and gives any tick of it, the same way for a closed and a growing file. Map and HUD build on it.

- Known gap: records above 60 MB unpacked are refused until they are read in parts.
- Known gap: no record holds a running action yet; its field name is a guess kept in one place.

