---
status: historical
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20261224-REPLAY-CHUNKS-SKIP-SURVIVAL-TICKS-AND-THE-MANIFEST-REPORTS-NO-LOSS
artifact_type: plan
tags: [observability, engine]
---

# Plan

## Design read
rpg-planner-ubuntu, 2026-12-24: OK to code after five changes, all taken below: (a) real ranges are 100 then 101 ticks per chunk, rotation points kept; first chunk starts at the first tick that ran; (b) the contract says a `TICK_END` carries the tick after; (c) a tick is recorded only when its `REFINED_UPDATE` was kept (this removes the `RUN_START` limit of the first draft); (d) one `unwritten_chunks` list replaces the failed-write and skipped-rotation counts; `write_failed` only when the chunk write fails; (e) the contract defines a complete stream. Not in this PR: `replay_problem` in the cognition gate reads only `dropped_events` (the planner raises it with testing-planner).

## Change (src/engine/replay_manager.py, src/engine/replay_buffer.py; no kernel change)
1. **One tick label in the manifest: the tick that ran** (the `REFINED_UPDATE` tick, one less than the `on_tick_end` argument). For 350 ticks the ranges are `[0,99]`, `[100,200]`, `[201,301]`, `[302,349]` (today `[0,100]`, `[101,201]`, `[202,302]`, `[303,303]`). The rotation state keeps its post-advance label, so rotation points and chunk files do not change. The first chunk starts at the first tick that ran.
2. **`ticks_without_replay: {"ranges": [[first, last], ...], "total": n}`**: `emit` notes a kept `REFINED_UPDATE`; `on_tick_end(t)` adds tick `t-1` to the open missing range when none was kept. Written at finalize.
3. **`unwritten_chunks: [{id, start_tick, end_tick, event_count, cause}]`**, cause `write_failed` (`persist_chunk` returned False; it catches its own errors) or `final_rotation_skipped`. Written at finalize.
4. **`metrics.evicted_events`**: `ReplayBuffer.record` counts an append that pushed out the oldest item under `EVICT_OLDEST`. `dropped_events` unchanged.
5. **Last chunk end** = last tick that ran.
6. **Contract**: label rule with the `TICK_END` note, the new fields, the complete-stream rule, the Limit line rewritten.

## Durable state
Run metadata in `manifest.json` only (new fields at finalize; chunk entries per write as today). No simulation state, no wall-clock value, no change to chunk bytes or the state hash. A manifest without the fields (crash, older run) means unknown.

## Scope guards
No capture in SURVIVAL; no governor change; no write-path speed-up (the second serialisation for the size average is a flag only, #715 7277753834).

## Acceptance map
| AC | test |
|---|---|
| forced SURVIVAL span = missing range; none without SURVIVAL; fails before | real-kernel tests (governor returns SURVIVAL for ticks 10..19; control without); all 20 new tests fail on the old code |
| `no_replay`: no events, manifest lists every tick | real-kernel test with the `no_replay` flag |
| eviction and failed write each counted | `evicted_events` test; `unwritten_chunks` tests for a refusing sink and a real write error |
| last chunk `end_tick` is its last tick | ranges over four chunks checked against the `REFINED_UPDATE` ticks in the files; run starting at tick 1 |
| chunk bytes equal, state hash unchanged | evidence run, main vs branch |
| `metrics.dropped_events` readers work | existing replay tests unchanged and passing |
