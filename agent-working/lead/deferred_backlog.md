---
status: active
layer: ai
authority: P2
audience: agent
tags: [ai, process-improvement]
---

# Lead-planner deferred backlog

## D1. The API read side can stall the engine loop (Option A: immutable per-tick snapshot by reference swap)
- Decided 2026-11-07, owner via personal-career: plan for a LATER batch, after TCK-20261107-A-RESTORED-SCENARIO-CHECKPOINT-DRAWS-FROM-SEED-0. Not in the next batch. No ticket yet. File it on the owner's go; the work is rpg-planner's.
- Defect (b), checked at bb70d0cb5:
  - `V2EngineManager._update_latest_state` (src/api/engine_manager.py:143-150) holds `_state_lock` while it updates the read cache and computes the summary and the delta.
  - get_full_snapshot (:193-200) presents O(N) under the same lock, and so do get_entities_paged, get_entity and get_entity_quests (:201-232).
  - So a slow API read delays the engine thread's publish after `tick_once` (`_run_loop`, ~:300-308).
  - ReadModelCache is mutable, with its own RLock, and fills lazily on a read miss.
- Option A:
  - Build a frozen PublishedTick (tick, state ref, summary, delta, read-only DTO maps) outside the lock, re-presenting only dirty entities.
  - Publish it with one reference assignment. Readers read the reference once, take no lock and never write.
  - Rejected for now: B, a projector thread fed by deltas. REFINED_UPDATE stops in SURVIVAL, and it adds staleness. C, a separate read store, is overkill.
- Tests:
  - read methods take no `_state_lock` (structural);
  - a blocked publisher doesn't block reads, and the reader gets the previous tick;
  - summary, delta and state carry the same tick;
  - staleness bound: after a publish, reads see tick >= the published tick;
  - a slow reader doesn't delay the publish;
  - read latency under load is a report-only benchmark.
  - Keep tests/integration/kernel/test_read_models_do_not_move_the_run.py (40 ticks, audit hash) green.
- Size: one standard ticket, about 150-300 lines plus tests (src/api). Moving the scenario routes off live kernel state (scenarios.py:47-53, scenario_checkpoint.py:37) is optional, a second small ticket.
- Wording reminder (owner): the CV says "in-process CQRS-like projection". Until D1 ships, never say lock-free, non-blocking reads, "the API can't affect the simulation", eventually consistent, or separate read store. After it ships: "immutable per-tick projection published by reference swap, with no lock on the read path (in-process)".

## D2. reviewer_replay_check.md says "sequential", but the default CLI runs concurrent
- cli_default sets max_worker_count=4 (src/config/loader.py:35) and no --workers keeps it (src/cli/entry.py:195-201), so `make replay-check` runs ConcurrentExecutionAdapter (kernel.py:194-198).
- docs/guides/reviewer_replay_check.md:46 says "sequential execution".
- Found by reading, not run. Owner decision pending: route to the guide's owner, or confirm first with a short run.

## D3. DONE: README run line env var fixed in #844
- README.md "Headless CLI mode" says `OBS_MODE=DEBUG python3 -m src cli ...`, but ObservabilityConfig.get_mode reads only SIM_OBS_MODE or RPG_OBS_MODE (src/observability/config.py:291), and the Makefile uses SIM_OBS_MODE (:183). So the README line has no effect.
- I missed it in #843. Fix: `SIM_OBS_MODE=DEBUG`. It rides with the next lead PR that closes a ticket.

## D4. Event recording costs tick time; move it out of the engine (off-process, async first)
- Raised 2026-11-22 by the owner, while reading the O3 trace times. The O3 trace (recording OFF) ran about 45-75 ms/tick on frontier_living_world. The births gate harness (recording ON, births code) ran 144-193 ms/tick. Neither cause has been split out by measurement.
- Defect, from reading at 613a8365b: `EventRecorder.record()` (src/observability/event_recorder.py:180-) runs on the tick thread for every event. It counts by type, checks the mode against the queue fill, appends to the capped buffer, builds an ObservabilityEventEnvelope, and does a locked try_push. QueueDrainWorker (src/observability/queue.py:87-, :116) is a THREAD in the same process, so its JSON, file and SimQ work shares the GIL with the tick. The contract (docs/architecture/observability_hot_path_safety_contract.md) promises "bounded and non-blocking", not "free".
- Direction (the owner's ask: about 99.9% of the effort outside the core engine):
  - The engine appends plain tuples (tick, type_id, ids, value) per event to a per-tick batch or a shared-memory ring, and hands it off once per tick.
  - A consumer PROCESS on the other core does the envelope, counts, mode, JSON, file and SimQ work.
  - Further option: derive events in the consumer from the typed per-tick updates the engine already makes.
  - Not asyncio (same thread). Not a multiprocessing.Queue (it pickles on the tick thread).
  - Free-threaded Python 3.13t/3.14 is an option only, after a dependency check.
- Limits to design around:
  - The gate needs lossless recording, so a full ring makes the engine wait. The consumer must be faster on average, with a ring sized for bursts.
  - Determinism: the consumer never feeds back into the sim.
  - Expect a recording-on run within a few % of recording-off, not zero.
- Order:
  1. AFTER the re-record and births: one small heavy-slot run, same code, recording ON vs OFF (audit_mode, idle, sequential), to size the share.
  2. If the share is large: an ADR under docs/architecture/ (lead-owned).
  3. Then implementation.
- Owner (2026-11-22): give it to the perf seats, or a new observability/kernel-optimization seat, so it doesn't affect or conflict with the main RPG work.
  - Routing fact: src/** routes to rpg-planner (registries/session_roles.yaml:142), and "core windows are opened by the owner with RPG-core". So a perf seat editing src/observability or src/engine needs an owner-opened core window, coordinated with rpg-planner.
  - A new seat needs a session_roles registry entry, which is agent-working-designer's.
  - No seat change yet. perf-planner and perf-implementer were closed by the owner on 11-21.
- No ticket yet. File it on the owner's go, when step 1 is due.
- 2026-11-22 update (#715 7075402333): the owner relaunched perf-planner to start step 1 now, as a measurement plan only. The run goes in a slot gap under its own GO, never ahead of the O3 motive trace. No src change before the gate motive/ledger change merges.
- 2026-11-22 correction (perf-planner, read-only): the 144-193 ms/tick "recording ON" figure also includes REPLAY. build_kernel leaves replay on, and the O3 kit forces no_replay under OFF (person_attack_spy.py:438). perf's first OFF arm, with replay left on, read 210 ms/tick and wrote 333 MB of replay chunks. So replay may be a large cost of its own: measure observability with no_replay in both arms, and price replay separately.
- 2026-11-22 RESULT (#715 7076356407): with replay off in both arms, the whole observability stack costs ~6.5 ms/tick (~15%, range 6-22%) on FLW s42 (OFF 44.0, LIGHT 50.5 ms; LIGHT noisy), with equal final hashes. Moving recording off-process could save at most that much. Replay looks far bigger (one replay-on OFF arm: 210 ms/tick, unpaired). Next step pending the owner: replay 2x2, step 1b, or seed 43.
- 2026-11-22 REPLAY RESULT (#715 7077235935): with observability OFF in both arms, replay costs ~71.5 ms/tick (39.5 -> 111.0, 2.8x), growing over the run (+31% in the 2nd half), p95 248 ms, 349 MB of chunks per 5000t, equal hashes. That is ~11x observability. The off-process recording idea is now secondary; the replay write path is the main tick-cost lever. Step 1b and seed 43 are held.
