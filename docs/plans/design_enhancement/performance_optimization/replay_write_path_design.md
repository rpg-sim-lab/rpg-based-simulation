---
status: active
layer: performance
authority: P2
audience: developer
tags: [performance, observability]
---

# Replay write path: where the 71.5 ms per tick is, and what can move off the tick thread

**Status: DESIGN. No `src/` change. Section 2 was measured on 2026-11-24 (section 2a); the hypothesis below holds.** It is read-only analysis of `main` 494098c9d. Baseline: the D4 result (replay on costs about 71.5 ms per tick, 2.8 times; #715 7077235935; ticket `TCK-20261122-WHAT-OBSERVABILITY-COSTS-THE-TICK-RECORDING-ON-VS-OFF-ON-MAIN`, "loaded host, pinned cpus 4-5", provisional).

## 1. The premise needs correcting before any design

The request was to move replay serialization and chunk writes off the tick thread. Reading the code, **chunk serialization and writing are already off it**:

| Step | Where | Thread |
|---|---|---|
| `_rotate_chunk` submits `_execute_persistence` | `replay_manager.py` (`ThreadPoolExecutor(max_workers=1)`) | tick thread submits, worker runs |
| `_clean_for_json`, `json.dumps`, file write | `ReplaySink.persist_chunk` | worker |
| second `json.dumps(..., default=str)` of the same chunk, only to size it | `_execute_persistence` | worker |
| manifest rewrite per chunk | `_execute_persistence` | worker |
| final rotation, manifest | `finalize` | tick thread, at shutdown (timed separately in the kit) |

What stays on the tick thread, per tick, when `replay_allowed` is true:

1. **`CanonicalHashScheduler().compute_digest(state, tick, reason="replay")`** at `kernel.py` `_phase_persistence`, run when `audit_mode` or richness is `FULL`. `"replay"` is a sanctioned reason, so it is a **full `CanonicalStateHasher.get_hash`: `json.dumps(sort_keys=True)` of the whole state plus SHA-256, every tick.** The D4 kernel runs `audit_mode`, so this ran in every replay-on tick.
2. **`state.fingerprint()`** (`StateFingerprinter.get_fingerprint`), built into the `REFINED_UPDATE` payload every tick (`kernel.py`, in the refinement phase).
3. Building two `TraceEvent` objects per tick and `buffer.record` (cheap).
4. Indirect: the worker thread's `_clean_for_json` and two `json.dumps` calls run under the GIL and slow the tick thread while a chunk is being written.

Items 1 and 2 are whole-state serialization on the hot path, which `observability_hot_path_safety_contract.md` section 3 lists as forbidden ("log serialization of large tables or complete states"). **Hypothesis H: items 1 and 2 are most of the 71.5 ms; item 4 is a smaller share; the chunk write itself is not the cost.** This is unmeasured: nothing so far splits the 71.5 ms. Moving writes "off-process" would not touch items 1 and 2.

## 2. Step 0 (before any design choice): attribute the 71.5 ms

One measurement, under kit v2, same conditions as D4 (the D4 world, seed 42, PROD_SMALL, `audit_mode`, pinned cpus 4-5), replay on, observability LIGHT. Needs lead's GO.

- **Arm A, as D4**: replay on (reference, already measured; re-run only for pairing on the same day).
- **Arm B, digest only**: replay on, but the kit wraps `CanonicalHashScheduler.compute_digest` to return the not-computed record (kit-side wrapper, no `src/` change). Delta A to B is the digest cost.
- **Arm C, fingerprint only**: as B plus the kit stubs `AuthoritativeState.fingerprint` to a constant. Delta B to C is the fingerprint cost.
- **Arm D, ON vs OFF floor**: replay off (already measured).
- Remainder, C minus D, is event construction plus GIL contention from the worker.

These arms **do not change replay bytes in the product**; they only attribute cost in an instrumented kit, so the determinism rule is not engaged by the measurement. A `py-spy` callee split of the replay-on arm is the cross-check (also needs a GO). Decision rule: if digest plus fingerprint are under about 60 percent of the 71.5 ms, the worker-side path (section 4, option C) matters; otherwise sections 3 and 4 options A and B matter.

## 2a. Result of step 0 (2026-11-24; loaded host, pinned cpus 4-5, PROVISIONAL)

**Correction 2026-11-29 (swap label).** The result file of this series, `obs_attr_result.md`, records swap-out 0 in all 7 arms. That is wrong. The kit's swap check was faulty: it read 0 for any run that reached `vmstat`'s repeated header (about 44 s), whatever the later rows held. Its kept `vmstat` files show swap-out in 6 of the 7 arms (the second no-stub arm had none; largest sample 70984 KiB/s). The label is wrong and the values are not re-established. The figures below are unchanged; whether the swapping affected them is not known.

7 arms, 2000 ticks, seed 42, final hashes all equal; result file `obs_attr_result.md` (kit v3). Replay on 178.4 ms; digest stubbed 104.1; digest and fingerprint stubbed 99.2; replay off 86.5. **The digest is about 74 ms (81 %) of the 92 ms replay cost; the fingerprint about 5 ms (noise); the remainder about 13 ms.** Hypothesis H holds for the digest and fails for the fingerprint. The cost growth over the run is the digest. Sections 3 and 4 below are read with that: the worker-side item W matters at most for the remaining 13 ms.

## 2b. Result of AC5, the replay-digest memo (2026-11-24; loaded host, pinned cpus 4-5, steal 0, swap 0, PROVISIONAL)

**Correction 2026-11-29 (swap label).** "swap 0" in this heading was recorded and is wrong. The kit's swap check was faulty: it read 0 for any run that reached `vmstat`'s repeated header (about 44 s), whatever the later rows held. The kept `vmstat` files show swap-out in all 6 arms (largest sample 78768 KiB/s). The label is wrong and the values are not re-established. The figures are unchanged; whether the swapping affected them is not known. The steal reading and the hash equality do not depend on this check.

Before tree 4f2f284cb, after tree 2adee5a6c (kernel-owned `CanonicalFragmentMemo`, strategic and social strata), series B1 A1 N1 N2 A2 B2 (N = after tree with the memo audit stubbed in the kit), replay on, seed 42, 2020 ticks including warmup; result file `obs_ac5_result.md`. **All six final hashes are equal (a218d9de3c7c): the memo is byte-neutral in this mode.** Mean ms per tick: B 186.6 and 266.6, A 163.3 and 171.7, N 157.0 and 158.5. **The gain is not resolved on this host**: the two before arms are the same tree and differ by 43 %, so a 12 % pair gain and a 6 to 13 ms audit share are inside the noise floor and are not claims. The cost growth over the run is smaller after (10 to 23 %) than in the clean before arm (58 %), a shape only. A direct timer around the digest and the audit call (kit v5) is the proposed way to settle it.

## 2c. Direct timers on the digest and the audit (2026-11-29; loaded host, pinned cpus 4-5, steal 0, swap 0, PROVISIONAL)

**Correction 2026-11-29 (swap label).** "swap 0" in this heading was recorded and is wrong. The kit's swap check was faulty: it read 0 for any run that reached `vmstat`'s repeated header (about 44 s), whatever the later rows held. The kept `vmstat` files show swap-out in 2 of the 4 long arms: A2 (7 samples, largest 70986 KiB/s) and B2 (1 sample, 2 KiB/s); B1 and A1 show none. The label is wrong and the values, the 7.8 ms gain included, are not re-established. The figures are unchanged; whether the swapping affected them is not known. The steal reading and the hash equality do not depend on this check.

Same two trees as section 2b, series B1 A1 A2 B2 after two 100-tick smoke arms, kit v5 (`perf_counter_ns` around `compute_digest(reason="replay")` and around `CanonicalFragmentMemo.audit`), 2000 timed ticks; result file `obs_ac5v5_result.md`. The four final hashes are equal. **The digest ranges do not overlap**: before 97.8 and 102.1 s (spread 4.4 % of their mean), after 83.3 and 85.3 s (spread 2.3 %). **The memo takes 7.8 ms per tick off the digest on the mean (15.7 %); the four before-after arm pairs give 6.2 to 9.4 ms (12.8 to 18.4 %).** The digest is still 41.7 to 42.7 ms per tick after the memo. The audit costs about 32 ms per call, which over 20 calls is 0.32 ms per tick, paid only under `audit_mode`; it is outside the digest timer, so the net gain here is about 7.5 ms per tick. Limits: two arms per side, one world, one seed, replay on with `SIM_OBS_MODE=OFF`. Milliseconds are not comparable across days (whole ticks on the same trees were much slower in section 2b), so the 74.3 ms of section 2a must not be subtracted from these figures. Section 2b's statement that whole-tick time does not resolve the gain stands.

## 3. What would have to be true to move the digest and fingerprint off the tick thread

Both read the whole state at tick N while tick N+1 mutates it, so a background computation needs a **consistent snapshot**. Options:

| Option | Idea | Replay bytes | Cost | Verdict |
|---|---|---|---|---|
| A. Snapshot, hash in a worker thread | copy the canonical data on the tick thread, hash and serialize later | identical (same function on the same data) | `to_canonical_data` is the expensive part (it walks the state); the `json.dumps` and SHA-256 are the cheaper part and release the GIL only partly | gain limited to the dumps and hash share; **must be measured in arm form** |
| B. Off-process hasher | ship a snapshot to a process | identical | pickling the snapshot costs about as much as the walk; the worker-chunk ticket measured codec cost at 44-146 times compute per chunk | **rejected on evidence** (`TCK-20261115-WHAT-A-WORKER-CHUNK-COSTS-TO-ENCODE-AND-SHIP`) |
| C. Hash cadence or incremental hash | hash every N ticks, or per-dirty-set | **changes the replay** (digest field per tick) | large | **excluded by the constraint** (replay format and bytes identical); PERF-D5 point 4 also says the cadence is unchanged |
| D. Cheaper canonical walk, same output | optimise `to_canonical_data` and `StateFingerprinter` without changing output | identical | not a write-path change; belongs to the exact-optimisation track (M5) and `src/` is held | candidate, needs a lift |

Within the constraints, the only available mechanism is A or D. Neither is "async writer".

## 4. Worker-side path (the part that is already async)

Option W (small, independent of H): in `_execute_persistence`, the second `json.dumps(..., default=str)` exists only to estimate size for the rolling average and the budget check. Reusing the bytes `persist_chunk` already produced (return the length) removes one full serialization of every chunk from the worker, and so removes GIL contention. **Replay bytes are untouched** (the chunk file is written by `persist_chunk` as now; only the sizing source changes), but the rolling-average and budget-check input would change from the `default=str` form to the cleaned form, which differs slightly in size. That is a metrics change, not a replay change, and it must be called out. Gain is at most item 4 of section 1.

A real off-process writer (pipe the live `TraceEvent` objects to another process) is also rejected on the same codec evidence: `REFINED_UPDATE` carries the live `refined_update` object by reference, so it cannot be shipped without a serialization on the tick thread, which is the cost the change was meant to remove.

**Latent hazard found on the way:** the buffer holds `refined_update` by reference and the worker serializes it later. If any field of that object is mutated by a later tick before the chunk is written, the chunk differs from a synchronous write. Whether the object is immutable is not checked here; it is part of the determinism check below.

## 5. Constraints and how each is checked

- **Determinism and format byte-identical.** Check: run the same world, seed and ticks twice on the unchanged tree and once on the changed tree, replay on; compare per-chunk sha256 of `chunk_*.json`, the `final_state_hash`, and `manifest.json` with `start_time`, `end_time` and the `metrics` timing-free fields masked. Both end hashes and every chunk hash must match. An existing replay test set is the second check (`replay_test_matrix.md`).
- **Hot-path contract.** Anything that serializes a snapshot on the tick thread (option A) is a contract section 3 exception and needs an owner-approved amendment to that contract, or must stay under the cost it removes. State this explicitly when asking.
- **Governor paths.** `no_replay` makes `replay_allowed` false, so neither emit nor digest runs; unchanged by W and A. The buffer-drop path (`BoundedBuffer` eviction, `dropped_events_count`) is on the tick thread and unchanged. `pressure_report` reads `_inflight_count`; any change that alters when a task counts as in flight (option A would add a hash stage) must keep `pending_flushes` and `pressure_report` semantics. A test pair: saturate the inflight limit and confirm `reduce_replay_richness` / `disable_replay_capture` still fire at the same counts.
- **Measure before and after under kit v2**, same arms as D4 (`MODE:NO_REPLAY` tokens), loaded host, pinned cpus 4-5, steal and swap recorded, one GO per run.

## 6. Recommendation and sequencing

1. Step 0, attribution (section 2): one series, one GO. Without it any design is guessing.
2. If H holds, the useful work is **D** (cheaper canonical walk and fingerprint with identical output) and possibly **A**; both are `src/` changes owned by rpg-planner, so this is a brief for that seat, with the identical-output check as acceptance. No implementer seat is needed for the design; a perf-implementer is needed only for the kit arms in step 0, which I can run myself.
3. W is a small safe change; bundle it with whichever of the above lands.
4. If H fails (digest and fingerprint small), the cost is in the worker path and a different design is needed; step 0 will say so.

## 7. Open questions for the owner

- Is whole-state digest every tick in replay required, or only in `audit_mode`? Today `FULL` richness also triggers it. A cadence change is excluded by this brief, but the owner may want that option opened separately.
- Is a hot-path contract exception acceptable for a snapshot-and-hash-later design?
