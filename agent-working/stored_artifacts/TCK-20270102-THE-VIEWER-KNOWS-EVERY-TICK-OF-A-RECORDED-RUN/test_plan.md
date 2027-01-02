---
ticket_id: TCK-20270102-THE-VIEWER-KNOWS-EVERY-TICK-OF-A-RECORDED-RUN
artifact_type: test_plan
status: active
layer: viewer
authority: P2
audience: agent
date: 2027-01-02
tags: [architecture, rendering]
---

# Test plan: the viewer knows every tick of a recorded run

gdUnit4 tests in `viewer/test/core/`. They read the real fixtures in `tests/fixtures/review_record/` from the repository (path worked out from `res://`), never a copy. Small cases use rows written in the test.

**Part 1, reading**
- `frontier_living_world_42.jsonl`: no problems; first and last tick; kinds; ids and tiles are whole numbers.
- Every tick read in order equals the same tick by a jump, in a fixed mixed order of ticks (forward, back, same twice).
- hole: ticks 25 to 27 and everything up to the next key are a gap; no body has a state in it; the gap's line is the shared text. size_cap, unclosed: the problem texts of the web page, all whole ticks readable. wrong_schema, footer only, empty file, no record at all: refused with a message, no crash.
- Three bad lines of different kinds (cut, a number, a tick row without `bodies`) are counted and the rest is read.
- A body on its death tick is there with `alive` false, and on the next tick is not. A `gone` body likewise. A body absent from a key is gone.
- An unknown row type, mark kind and body field change nothing; the unknown field is readable by its name.
- The gz form of a file gives the same record.

**Part 2, clock, state, sources**
- Clock: half a tick of time moves nothing, the rest is kept; speed change keeps the tick; pause, step back at the first tick, step on at the last tick; a long frame does not pass the end.
- A file fed in pieces of 1, 7 and 4096 bytes gives the same pictures at every tick as the whole file; `now` moves as rows arrive; the closed file pauses at the end.
- State: open A, open B, back gives A and its tick; back on an empty list does nothing; opening the same thing twice tells once; selection is empty for an event, a people and the world.
- Two sources with different records: playing one leaves the other's tick, picture and opened things alone.
- A missing field is `not recorded`, and is told apart from null, 0 and false.

**Part 3, worked-out values**
- The five shared timelines and headings, line for line.
- Fights: a fight ends after the quiet ticks; two at once by different pairs; cut by a gap.
- Deaths: with killer, without, by a hazard. Number alive equals a count made from the key rows, at three ticks.
- Action shown: runs; ends and stays; the setting 0 shows nothing afterwards; a new action replaces it; death replaces it; paused one tick after the end shows none.

Not tested here: pictures, clicks, a live server.

- `viewer/test/every_script_loads_test.gd` is already on the branch: it loads every script outside `addons/`, because the engine's import says nothing about a script that does not parse. Keep it and keep it green.
