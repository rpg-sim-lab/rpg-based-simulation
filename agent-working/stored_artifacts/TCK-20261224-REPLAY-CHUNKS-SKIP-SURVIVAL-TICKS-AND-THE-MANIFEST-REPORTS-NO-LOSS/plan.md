---
status: active
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20261224-REPLAY-CHUNKS-SKIP-SURVIVAL-TICKS-AND-THE-MANIFEST-REPORTS-NO-LOSS
artifact_type: plan
tags: [observability, engine]
---

# Plan

## Change (src/engine/replay_manager.py, src/engine/replay_buffer.py; no kernel change)
1. **One tick label in the manifest: the tick that ran.** That is the `REFINED_UPDATE` tick, one less than the `on_tick_end` argument. Chunk ranges become `[0, 99]`, `[100, 199]`, ... Chunk files do not change; no code reads the old ranges.
2. **Ticks without replay.** `ReplayManager` counts events kept by `emit` since the last `on_tick_end`. In `on_tick_end(t)`, a count of zero adds tick `t-1` to the current missing range (or opens one). `finalize` writes `ticks_without_replay: {"ranges": [[first, last], ...], "total": n}`, ranges inclusive and in the same label. Covers SURVIVAL, `no_replay` and any other cause with one rule.
3. **Other losses** under `metrics`, next to `dropped_events` (kept unchanged):
   - `evicted_events`: `ReplayBuffer.record` counts an append that pushed out the oldest item under `EVICT_OLDEST`.
   - `failed_chunk_writes` and `events_in_failed_chunks`: `_execute_persistence` counts a False return or an exception, under `_manifest_lock` (it runs on the executor thread).
   - `final_rotation_skipped` (bool) and `events_not_written` (events left in the buffer when the final rotation is skipped).
4. **Last chunk end.** `finalize` passes the last tick seen by `on_tick_end` (in the ran-tick label), not the chunk's start.
5. **Contract.** `docs/engine/contracts/replay_contract.md`: state the label and the new fields; rewrite the SURVIVAL Limit line to what is then true (the manifest names the missing ticks; capture in SURVIVAL stays off; chunks are byte-equal only between runs with the same missing ranges). `docs/engine/matrices/replay_mode_matrix.md` if it lists manifest fields.

## Durable state
Run metadata in `manifest.json` only, written at finalize (the chunk entries as today, per write). No simulation state, no wall-clock value, no change to chunk bytes or the state hash.

## Known limit
`RUN_START` is emitted before the first tick and counts toward tick 0, so a tick 0 already in SURVIVAL would not be listed. The governor cannot leave NORMAL in the first ticks (the overrun check starts after tick 5), so this is stated, not fixed.

## Scope guards
No capture in SURVIVAL; no governor change; no write-path speed-up (the second serialisation for the size average is a flag only, #715 7277753834).

## Acceptance map
| AC | test |
|---|---|
| forced SURVIVAL span = missing range; none without SURVIVAL; fails before | real-kernel test, governor patched to SURVIVAL for ticks 10..19 |
| `no_replay`: no events, manifest lists every tick | real-kernel test with `no_replay` flag |
| eviction and failed write each counted | unit tests on ReplayBuffer / ReplayManager with a failing sink |
| last chunk `end_tick` is its last tick | unit + real-kernel test |
| chunk bytes equal, state hash unchanged | chunk sha256 and final state hash on main vs branch, one world, seed, PYTHONHASHSEED |
| `metrics.dropped_events` readers work | existing tests unchanged and passing |
