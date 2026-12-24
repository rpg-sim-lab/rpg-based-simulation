---
status: historical
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20261224-REPLAY-CHUNKS-SKIP-SURVIVAL-TICKS-AND-THE-MANIFEST-REPORTS-NO-LOSS
artifact_type: investigation
tags: [observability, engine]
---

# Investigation

## How a tick reaches the replay
Per tick the kernel emits `REFINED_UPDATE` in resolution, labelled with the tick before advancement (T), then advances, then emits `TICK_END` in persistence labelled T+1 and calls `ReplayManager.on_tick_end(T+1)`. Both emits are guarded by `self._current_policy.replay_allowed`; the policy is set once per tick in `_phase_init`. `on_tick_end` runs every tick, whatever the policy. `RUN_START` (tick 0) is emitted once before the first tick, and only when a run-start digest is due.

## Where loss happens, and what the manifest says today
| loss | where | reported today |
|---|---|---|
| tick with no capture (SURVIVAL, `no_replay`) | kernel skips both emits; `emit` also returns early | no |
| buffer full under `TRUNCATE_NEWEST` (FORENSIC_SHORT_RUN) | `BoundedBuffer.append` returns False | yes, `metrics.dropped_events` |
| buffer full under `EVICT_OLDEST` (every other mode) | `append` pops the oldest and returns True | no |
| chunk write fails | `ReplaySink.persist_chunk` returns False, or `_execute_persistence` raises | no: the chunk is just absent from `chunks` |
| final rotation skipped | `finalize` sets status `SKIPPED_TIMEOUT` | only as status; the events left in the buffer are not counted |

## Chunk tick ranges
`_rotate_chunk(end_tick)` takes the `on_tick_end` argument (post-advance label). Chunk 0 is `[0, 100]` by that label, and holds `REFINED_UPDATE` 0..99 and `TICK_END` 1..100; chunk 1 is `[101, 201]` with `REFINED_UPDATE` 100..200. The range is one off from the `REFINED_UPDATE` ticks a reader looks at. `finalize` passes `self._chunk_start_tick` as the last chunk's end, so its `end_tick` equals its `start_tick`.

## Readers
No code in `src/`, `tools/` or `frontend/` reads `chunks[].start_tick`/`end_tick` (grep). `tools/rpg_measure/replay_reader.py` reads chunk files only. `metrics.dropped_events` is read by tests only (`tests/unit/kernel/test_replay_pressure.py`, `test_replay_chunk_rotation.py`).
