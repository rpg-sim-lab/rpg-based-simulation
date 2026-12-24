---
status: active
layer: engine
authority: P1
audience: developer
---

# Replay and Bounded Persistence Contract

## Purpose
The Replay System provides a non-authoritative stream of simulation events for diagnostics and forensics. It must operate within strict resource boundaries to ensure that persistence overhead never destabilizes the simulation.

## Replay Scope
- **Non-Authoritative**: Replay is a secondary observer. Failure to persist replay data MUST NOT affect simulation integrity or world state.
- **Streaming Model**: Data is emitted incrementally. Whole-run in-memory accumulation is forbidden.
- **Ordered**: Replay events MUST match the authoritative execution order defined by the Kernel.

## Capture Semantics
- **Events**: Only declared `TraceEvent` objects are eligible for capture.
- **Markers**: Chunks should include periodic "Checkpoint Markers" (State summaries) to allow random access during playback.
- **Minimalism**: By default, only Entity Actions and Kernel Phase transitions are captured. Subsystem internal state is excluded unless explicitly requested by mode.

## Staging and Windowing
- **Bounded Staging**: The in-memory buffer (`ReplayBuffer`) has a hard-coded limit defined by the `RuntimeProfile` (`max_replay_buffer_kb`).
- **Non-Blocking**: Kernel emission is non-blocking. If the buffer is full, events are dropped according to the Waterfall Policy.

## Chunking and Rotation
- **Deterministic Rotation**: Chunks are rotated based on:
    1. Maximum Byte Size (e.g., 5MB).
    2. Maximum Tick Count (e.g., 100 ticks).
- **Immutability**: Once a chunk is closed and written, it is considered immutable.
- **Manifest**: Each run contains a `manifest.json` that tracks the sequence of chunks and the runtime configuration.
- **Manifest tick label** (`TCK-20261224-REPLAY-CHUNKS-SKIP-SURVIVAL-TICKS-AND-THE-MANIFEST-REPORTS-NO-LOSS`): every tick in the manifest is the tick that ran, the tick its `REFINED_UPDATE` carries. A `TICK_END` row carries the tick after the one that ran (its digest is of the state after that tick), so tick 100's `TICK_END` sits in chunk `[0, 99]`. A chunk's `start_tick` and `end_tick` are inclusive; the first chunk starts at the run's first tick that ran (a staged scene can start at 1), and the last chunk ends at the last tick that ran. Rotation points are unchanged: the first chunk holds 100 ticks, each later one 101 (stated, not fixed).
- **Lost ticks and chunks** (`TCK-20261224-REPLAY-CHUNKS-SKIP-SURVIVAL-TICKS-AND-THE-MANIFEST-REPORTS-NO-LOSS`), written at finalize:
  - `ticks_without_replay`: `{"ranges": [[first, last], ...], "total": n}`, inclusive. A tick counts as recorded only when its `REFINED_UPDATE` was kept in the buffer; a `RUN_START` or `TICK_END` alone does not. This covers SURVIVAL, `no_replay` and a policy-filtered or truncated update with one rule.
  - `unwritten_chunks`: `[{"id", "start_tick", "end_tick", "event_count", "cause"}]`, `cause` `write_failed` (the chunk file write itself failed, not the manifest write after it) or `final_rotation_skipped` (finalize had no budget left for the last chunk).
  - `metrics.evicted_events`: events pushed out of a full buffer under `EVICT_OLDEST`. `metrics.dropped_events` keeps its meaning: events refused by a full buffer under `TRUNCATE_NEWEST`.
- **Complete stream** (`TCK-20261224-REPLAY-CHUNKS-SKIP-SURVIVAL-TICKS-AND-THE-MANIFEST-REPORTS-NO-LOSS`): a run's replay is complete when `status` is `COMPLETED`, `ticks_without_replay.ranges` and `unwritten_chunks` are empty, and `dropped_events` and `evicted_events` are both 0. A manifest still `IN_PROGRESS` (a crash), or one written before these fields existed, lacks them: that means unknown, not complete.
- **No wall-clock value in a chunk** (`TCK-20261124-A-WALL-CLOCK-TIMER-IN-THE-REPLAY-STREAM-MAKES-REPLAY-FILES-NON-REPRODUCIBLE`): the `REFINED_UPDATE` event carries `StateUpdate.replay_form()`, not the kernel's own update. `sub_phase_costs` is empty and the keys in `WALL_CLOCK_METRIC_KEYS` (`src/core/updates.py`: `cooperation_phase_ms`, `world_emergence_ms`) are absent from `metric_counters`; counts such as `cooperation_evaluations` stay. Each entity in `entities_add` is a copy with an empty `timeline` (`TCK-20261129-A-REPLAYED-ADDED-ENTITY-CARRIES-ITS-LIVE-TIMELINE-SO-THE-CHUNK-IS-NOT-REPRODUCIBLE`): the live timeline holds events with a random id and wall-clock times and changes after the emit. Two runs of one world and seed write byte-equal `chunk_*.json` (tier DET-PORT-0; no run id is written into a chunk), also at different `PYTHONHASHSEED` values: a set or frozenset is written sorted, numbers by value and other members, NaN included, by their JSON text (`TCK-20261222-REPLAY-CHUNKS-WRITE-STRING-SETS-IN-HASH-SEED-ORDER`). Only sets are put in order: a dict built by iterating a string set keeps that insertion order (none is known). `manifest.json` still holds `start_time` and `end_time`, and the run manifest holds `started_at` and `ended_at`: run metadata, not replayed content. Limit: a new timer written into `metric_counters` leaks into the chunks until it is added to the set; `tests/unit/engine/test_replay_chunks_are_reproducible.py` fails on any float leaf there.

## Sink Pressure and Quota
- **Backpressure**: The Persistence Sink reports latency and storage status.
- **Degradation**: Under pressure, the Governor will downgrade replay richness or disable capture entirely.
- **Limit** (`TCK-20261224-REPLAY-CHUNKS-SKIP-SURVIVAL-TICKS-AND-THE-MANIFEST-REPORTS-NO-LOSS`): capture stays off in SURVIVAL, so a run that enters SURVIVAL misses those ticks; the manifest lists them in `ticks_without_replay`. SURVIVAL depends on wall-clock tick cost, so two runs of one seed can miss different ticks, and their chunks are byte-equal only when their missing ranges are equal (both empty for a run that never leaves NORMAL, CONSTRAINED or DEGRADED).
- **Quota Enforcement**: If the disk budget is exceeded, the oldest chunks are rotated out or new writes are suppressed.

## Backpressure Implementation (INFRA-198)

`ReplayManager` tracks in-flight async persist tasks via `_inflight_count` (protected by `_inflight_lock: threading.Lock`). The count is incremented before `executor.submit()` and decremented in the done-callback (`_on_persist_done()`).

**Key invariant**: `ReplayManager` never drops chunks or falls back to synchronous writes autonomously. All degradation decisions belong to the Governor. When `_inflight_count >= max_pending_flushes`, a warning is logged once per threshold crossing.

**`pressure_report() -> SubsystemPressureReport`**:
- `OK` when inflight / max_pending_flushes < 0.80
- `WARN` when ≥ 0.80 and < 1.00 — `degradation_action = "reduce_replay_richness"`
- `DEGRADED` when ≥ 1.00 — `degradation_action = "disable_replay_capture"`

**`replay_metrics() -> dict`**: returns `pending_flushes`, `chunks_persisted`, `bytes_pending_estimate` (rolling EMA of chunk sizes × inflight count).

## Safety Guarantees
- **Simulation Protection**: Replay IO pressure will never cause a spike in `tick_compute_ms` beyond the contractually allowed budget.
- **Memory Safety**: The replay subsystem has a verifiable memory floor and ceiling.

## Non-Goals
- Real-time streaming to remote sinks.
- Human-readable file formats (Compact binary preferred).
- Replay-driven state restoration (Authoritative state restoration is separate).
