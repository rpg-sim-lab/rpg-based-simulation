---
status: active
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20261129-REPLAY-STATE-HASH-FOLLOWS-A-DECLARED-CADENCE
artifact_type: investigation
date: 2026-11-29
tags: []
---

# investigation: TCK-20261129-REPLAY-STATE-HASH-FOLLOWS-A-DECLARED-CADENCE

Tree: aefbc36bd on rpg-ubuntu-replay-hash-cadence; `git diff 13a648fd0 HEAD -- src tests` is empty. Items marked **executed** were run; **inspected** were read only.

## 1. Red list when per-tick hashing stops (executed)

Method. A throwaway edit (src/engine/checkpoint.py +1, src/engine/kernel.py +15/-1) added the new status, hashed only at `tick % 100 == 0` under audit_mode (memo-free), and emitted `RUN_START`. Two env toggles restored today's per-tick path (`HC_EVERY_TICK=1`) or removed `RUN_START` (`HC_NO_RUN_START=1`). The edit emulates the cadence; it is not the design. It is reverted: `git diff -- src tests` is empty. Saved diff: /data/vboxuser/hc-redlist/probe/throwaway.diff.

Limits: `taskset -c 0-3`, 3G systemd scope, guard at 8 GB free on /data and 3 GB MemAvailable, one pytest at a time, basetemps under /data/vboxuser/hc-redlist/ (left in place). No area was narrowed.

| Set | Clean baseline | Edit (switch off, RUN_START on) |
|---|---|---|
| tests/unit/engine | 1447 passed, 3 skipped | **16 failed**, 1431 passed, 3 skipped |
| tests/unit/kernel | 141 passed | 141 passed |
| tests/unit/perf | 450 passed | 450 passed |
| extra replay readers (below) | 55 passed | 55 passed |
| tests/integration/kernel | 146 passed | 146 passed |
| tests/certification | 78 passed, 3 failed, 1 error, 1 skipped | the same, test for test |

Extra replay readers: tests/unit/replay, tests/cli/test_observability.py, tests/tools/test_replay_digest_kit.py, tests/tools/test_hash_callsite_inventory.py, tests/tools/test_perf_scenarios_placement.py, tests/integration/pipeline/test_phase_order.py, tests/unit/core/test_graceful_shutdown.py, tests/unit/core/test_non_blocking_io.py.

JUnit compare over all six sets: the same 2324 test ids in both arms, 16 changed from passed to failure, no other change. The baseline's own reds exist without the edit: `test_cert_long_run_stability.py` (`test_long_run_pure_stability`, `test_long_run_runtime_stability`, `test_long_run_determinism_parity`) and `test_world_compile_determinism.py::test_compile_report_contents` (error).

**Correction (planner, confirmed in both JUnit files):** all three long-run failures are the 600 s per-test limit (`TimeoutError`, 600.0 s in both arms), so "same test for test" shows nothing about them. `determinism_parity` and `pure_stability` run with `no_replay`, which the cadence cannot reach. `runtime_stability` runs live with replay on and is **not tested** by either arm (a shorter throwaway run on the real change is planned, plan G). The compile-report error is a teardown thread-leak check, the same in both arms.

The 16 new reds:

- `tests/unit/engine/test_canonical_digest_equals_reference.py` (14): `test_every_tick_of_a_real_world_digests_to_the_reference_warm_and_cold[2 worlds]`, `test_the_kernels_own_tick_end_digest_is_the_reference_digest`, `test_an_in_place_write_into_a_memoized_component_is_found_by_the_audit[2 worlds]`, `test_a_poisoned_memo_entry_and_a_caller_editing_the_returned_dict_are_found[2 worlds]`, `test_a_new_kernel_starts_with_an_empty_memo_and_the_memo_is_per_kernel`, `test_a_restore_that_fills_a_strategic_field_starts_with_an_empty_memo_and_digests_to_the_reference`, `test_the_grief_flush_on_a_warm_kernel_digests_to_the_reference`, `test_a_planted_in_place_write_raises_on_an_audit_tick_under_audit_mode`, `test_the_same_plant_without_audit_mode_raises_nothing_and_that_is_the_stated_limit`, `test_a_tick_that_is_not_a_multiple_of_the_period_runs_no_audit_and_the_audit_changes_nothing`, `test_a_poisoned_memo_entry_never_reaches_the_plain_final_digest_nor_an_entity_cache`.
- `tests/unit/engine/test_kernel_digest_via_scheduler.py` (2): `test_computed_tick_digest_is_typed_and_equals_the_flat_hash`, `test_audit_mode_still_forces_the_digest_when_replay_is_allowed`.

Attribution (the two files only, 41 tests):

| Toggles | Result |
|---|---|
| switch off, no RUN_START | 16 failed |
| switch on, RUN_START | 1 failed |
| switch on, no RUN_START | 41 passed |

So the cadence causes all 16. `RUN_START` alone also breaks one of them: `test_the_kernels_own_tick_end_digest_is_the_reference_digest` collects every payload that has `digest_status`, so it gets 13 where it expects 12.

### 1.1 A test that stays green and stops testing (executed)

`tests/unit/engine/test_replay_chunks_are_reproducible.py` is not in the red list. With the switch off its `_Run` (12 ticks) captured 12 `TICK_END` hashes, **0 non-null**.

- `test_replay_form_does_not_change_the_final_hash_or_any_tick_end_hash` asserts `old_emit.tick_end_hashes == run_a.tick_end_hashes`: twelve nulls against twelve nulls.
- The two byte-equal chunk tests would compare no state hash after tick 0.

Searched the other readers of `TICK_END`, `digest_status` and `chunk_*.json` under tests/ and tools/ (grep; inspected): I found no second test that compares per-tick values between runs. The kit's tests (test_replay_digest_kit.py) use synthetic events.

## 2. profile_hash at 13a648fd0 (executed)

| Profile | profile_hash |
|---|---|
| PROD_SMALL | `2e780d78a3be0b079f73655484461f64485dab79e6db57739705e688dcb44a47` |
| PROD_DEFAULT | `d1568bf623a13e03dcbe7909877cc5a93243914eab956d59a02fb3ed527424d7` |
| PROD_LARGE | `d595614396143862e602a67b7e5dbf0f5c6b7b84b42fcb214014a4f84189b4ce` |
| PROD_STRESS | `55dd462b4a3e63cfdd7010b5de121ace72d4de435469eff00ec77c1a8c16083b` |

`make_perf_profile("perf_pin", ram_mb=2048, workers=0)` depends on the host through `detected_hardware_class()` (src/perf/profiles.py). With the class fixed:

| Class | profile_hash |
|---|---|
| class_a | `32cfe9183a9bd8afa92b224ac90f044e09de8534e0d8a2c8db0dbcbd7304d91d` |
| class_b (this host) | `bf5e9c655456365dcea7e82375fd70bc78368998f498085578b4bd7efaaea6ab` |
| class_c | `b4c2e374819527630ca44bf904be307c939ba27211480d065251fdeed8397797` |

Pre-existing, perf's lane: today's `PERF_*_CANONICAL` hashes do not reproduce the tracked baselines' (512MB_LOCAL gives `c35787aea46969f0`, the stored one is `85651e6e721f60c5`) under any class. `SystemCadence` fields changed after the baseline commit 9accca4a. The cause is inferred; I did not run 9accca4a.

## 3. Trail wording (grep plus read; inspected)

To change in this PR:

| File | Lines |
|---|---|
| docs/engine/deterministic_execution.md | 18, 44 (check), 94, 96, 98, 100, 108, 171-173, 177, 192 (wrong: that test compares final hashes), 193 |
| docs/engine/kernel.md | 192-198 |
| docs/engine/known_limitations.md | 128-149, 154, 192 |
| docs/engine/state_update_compaction.md | 100 (check) |
| docs/architecture/distributed_workers_adr.md | 71 (lead's text) |
| docs/architecture/next_generation_engine_adr.md | 102 (lead's text) |
| docs/architecture/performance_optimization_decisions.md | perf's commits |
| docs/testing/requirement_traceability.md | 80 ("identical hash at every tick"); no owning seat (route.py: unowned) |
| docs/simulation_quality/event_type_coverage.md | 396 (TICK_END row); add RUN_START; unowned |
| docs/performance/hash_callsite_inventory.{md,json} | generated block; hand text 207-218 (K4); 306, 342-345, 350, 363 are the dated 2026-10-03 audit |
| docs/performance/benchmark_identity_schema.md | about 173 (also 289, 489) |
| docs/parity_ledger/infrastructure.yaml | INFRA-223 (2835-2856, still says "SKIPPED"), INFRA-363 (10923), INFRA-424 (12808-12823) |
| docs/parity_ledger/combat_movement.yaml | COMB-320 (4342) |
| docs/parity_ledger/social_narrative.yaml | SOC-263 (3953) |
| docs/parity_ledger/strategic_cognition.yaml | STRAT-268 (4189, 4202) |
| src/core/state.py docstrings | about 918 ("kernel's per-tick replay digest only"); also 830, 865 |

The last three ledger rows are **beyond the ticket's list**: they say "per-tick and final hash computation" and cite stale kernel lines. I found no ledger entry for `CanonicalFragmentMemo`.

Report only, no edit proposed:

- docs/engine/contracts/regression_and_verification.md:19 (replay.json "tick-by-tick ... world state hashes"): the runner it describes is not in the tree. A pre-existing stale line (planner ruling).
- docs/architecture/rollout_flag_decisions_m1.md:379: a dated code snippet (lead's file).
- docs/performance/optimization/baseline_invalidation_ledger.md:36: history, perf's lane. wall_clock_inventory.md:506 is about `on_tick_end`, not the hash.
- docs/guidelines/intentional_divergences.md 3630, 3667, 3858 and docs/audits D06:307: history.
- docs/plans/design_enhancement/performance_optimization/replay_write_path_design.md 27, 52, 56, 66, 95; rpg_core_handoff.md 332, 363, 424, 459; the roadmap at 193: history or description.

docs/plans/architecture (architecture-planner's; **not edited**):

| File | Still requires the full trail | Descriptive |
|---|---|---|
| conformance_suite_design.md | 96 (defines Trail as per-tick), 100 (Mode 1 same trail), 102 (Mode 3), 132, 140, 147 | 31, 49, 101 (final hash), 114 |
| distributed_workers_experiment_design.md | 168, 371, 515 | none found |
| next_generation_engine_feasibility_review.md | 376, 401, 474 | 243, 362 |
| engine_execution_modes_proposal.md | 91 ("byte-identical, every tick"), 140 (needing a trail means replay on; now it also needs the switch) | 98, 108, 113, 186-187, 217 |

Also faster_feature_testing_draft_tickets.md 196, 201, 215 (draft, descriptive). port_leak_audit.md:67 is unrelated.

## 4. Readers and counters of the replay stream, for RUN_START

| Reader or counter | Effect | Basis |
|---|---|---|
| `ReplayManager.emit` | filters on `replay_allowed`; the MINIMAL filter and `allow_subsystem_traces=False` both keep system `KERNEL` | inspected |
| `ReplayBuffer` retention (`capacity_kb * 4` items; EVICT_OLDEST, TRUNCATE_NEWEST in FORENSIC_SHORT_RUN) | with a one-item buffer (`max_replay_buffer_kb=0`) RUN_START would be evicted before the first rotation; larger buffers keep it | inspected |
| `on_tick_end` rotation (tick limit or utilization) | a saturation rotation can shift by one event; chunk 0's manifest `event_count` is +1 | inspected |
| `ReplaySink.persist_chunk` | serializes any event generically | inspected |
| warehouse adapters, clickhouse | read observability `events.jsonl`, not replay chunks; I found no reader of chunks in src | inspected (grep) |
| tools/rpg_measure/replay_digest_compare.py | reads `chunk_*.json` and compares bytes: RUN_START is also present with the switch on, so base-against-new chunk bytes differ by one event | inspected |
| replay fidelity and conformance tests: unit/kernel `test_replay_{chunk_rotation,contract,overflow,pressure,shutdown_budget}`, unit/engine `test_replay_chunks_are_reproducible`, `test_replay_backpressure`, `test_resource_budget_gate`, integration/kernel `test_event_replay`, `test_p1_replay_fidelity`, `test_replay_fidelity`, `test_kernel_boundaries`, certification `test_artifact_budget`, `test_phase_order`, `test_graceful_shutdown`, `test_non_blocking_io`, cli `test_observability`, perf `test_profile_tick_contract` | pass with RUN_START present | **executed** (section 1) |

The only pin the extra event breaks is the 13-against-12 count in section 1.

## 5. Final hash and values (executed on the throwaway edit)

Probe: frontier_living_world and crowded_frontier, seed 42, 201 ticks, `build_kernel` (audit_mode). Arms: base (unedited), off, on. Files: /data/vboxuser/hc-redlist/probe/{base,off,on}.json.

- Final hash identical in all three arms, and equal to `reference_digest` with all caches cleared, to `get_hash` with all caches cleared, and to `ShutdownResult.final_hash`. No stale cached dict showed up.
- Switch on: `TICK_END` equals base at all 201 ticks.
- Switch off: computed only RUN_START (tick 0) and ticks 100 and 200; 100 and 200 equal base's. Memo length 0 (base and on: 110 and 76).
- RUN_START identical in off and on (`fa348809e88d0fac...`, `ad28eed9d0f0bc9a...`).

So AC3 and AC4 held for the emulation. They must be run again on the real change.

## 6. Code facts the plan depends on (inspected)

- `compute_digest` has two callers in kernel.py: `_phase_persistence` and `shutdown`. `checkpoint.py` is imported at kernel.py:27.
- Size headroom: kernel.py 1350 of 1357 lines; `Kernel` 1308 of 1316; `_tick_once_inner` 123 of 123 (no room); `__init__` 257 of 268; PLC0415 ceiling 78, so no new local import.
- `tick_once` (383-398) calls `_tick_once_inner`, which takes `t0`; code in `tick_once` before that call is outside every phase timer.
- `hash_callsite_inventory.py --check docs/performance/hash_callsite_inventory.json` exits 0 on the clean tree. The tool marks every call inside checkpoint.py as "delegation inside a mechanism" and knows only `compute_hash` and `compute_digest`. If the cadence moves behind new scheduler methods, the kernel's replay caller row vanishes unless `MECHANISM_CLASSES` learns them.
- `test_kernel_digest_via_scheduler.py` spies on `compute_digest`; a scheduler method that calls `self.compute_digest` stays visible to it.
- route.py: tools/perf/** and docs/performance/** are perf-planner's; src/perf/benchmark_record.py is split rpg/perf.

## 7. The six sets on the real change (executed, 2f7b23e13, existing tests not yet adapted)

Compared test for test with the section 1 baseline; same limits. Results: /data/vboxuser/hc-redlist/real_full/.

- unit/engine: the same 16 reds as the emulation (same names); 123 new tests pass.
- extra replay readers: 1 new red, `test_hash_callsite_inventory.py::TestRealSource::test_known_kernel_call_sites_are_found_by_mechanism_not_line` (the 17th, predicted; the emulation kept the direct call); 3 new tests pass.
- unit/perf: 12 new tests pass. unit/kernel, integration/kernel, certification: unchanged test for test. The 3 long-run timeouts and the compile-report teardown error are as in the baseline. No test was removed.
- tests/tools as one process: no result (INTERNALERROR MemoryError). It is rerun in separate processes.
- AC3/AC4 on the real change: /data/vboxuser/hc-redlist/real/compare.txt (final hash one value per world across base, off and on; switch-on `TICK_END` equal at all 201 ticks).
- Import contracts on the committed tree: 17 kept, 0 broken (lint-imports 2.17 from the main checkout's .venv, `src` resolving to this worktree).

