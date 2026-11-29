---
status: active
layer: engine
authority: P2
audience: agent
ticket_id: TCK-20261129-REPLAY-STATE-HASH-FOLLOWS-A-DECLARED-CADENCE
artifact_type: test_plan
date: 2026-11-29
tags: []
---

# test_plan: TCK-20261129-REPLAY-STATE-HASH-FOLLOWS-A-DECLARED-CADENCE

Tests set the switch with `kernel._profile = kernel._profile.model_copy(update={"replay_digest_every_tick": True})`, the way `_force_full_scan` is set today. No gate-harness change.

## 1. New tests (tests/unit/engine, one new file unless noted)

| AC | Test | Shows |
|---|---|---|
| 1 | switch off, audit, one real world, 201 ticks | RUN_START and exactly ticks 100 and 200 computed, each equal to a fresh memo-free `get_hash` and to the canonical reference at that moment; every other `TICK_END` is null with `not_computed_cadence`, and there are 201 of them; memo empty; `compute_digest` called with reason "replay" only for the computed ticks (RUN_START, 100, 200) |
| 1 | the same run, chunks read from disk | RUN_START is in the written chunk: exactly one, system KERNEL, tick 0, the three keys, same hash |
| 2 | live, NORMAL | no `get_hash` call inside `tick_once` (spy); no RUN_START; `not_computed_cadence` |
| 2 | live, DEGRADED | `not_computed_live_policy`; no hash; no RUN_START |
| 2 | live, SURVIVAL | no `TICK_END`, no RUN_START |
| 2 | non-audit variants (pinned governor, `signals_zeroed`, CANONICAL signal contract without audit_mode) | all follow the live cadence |
| 6 | non-audit control, switch off, richness FULL and MINIMAL | no hash in either; only the status differs |
| 1 | scheduler unit table: replay_allowed x audit x richness x every_tick x tick in {0, 1, 99, 100, 200} | status, whether `compute_digest` was called, memo passed only with the switch on |
| 1 | audit, DEGRADED, tick 100 | computed |
| 1 | kernel started at tick > 0 under audit | no RUN_START |
| 1 | audit with replay not allowed | no RUN_START |
| 1 | RUN_START with the switch on | also emitted once |
| 5 | no separate planted-write test with the switch off (planner, 2026-11-29): the 201-tick audit run asserts memo length 0 and zero `raise_if_stale` calls, which covers it | the memo stays empty and no memo audit runs (today's detection is covered by the switch-on tests) |
| 4 | final hash, switch off against on, 2 real worlds | equal; also equal with all canonical caches cleared, and equal to `ShutdownResult.final_hash` |
| 8 | tests/unit/perf: four PROD literals and `make_perf_profile` with the class fixed to CLASS_B | equal to the 13a648fd0 values |
| 8 | switch True | a different profile hash |
| 8 | `RPG_REPLAY_DIGEST_EVERY_TICK` through ConfigLoader | the field is read |
| 8 | replay-on `collect_identity` | flags carry the key with the profile's value; `subject.flags` is unchanged |
| 8 | replay-off `collect_identity` | identity unchanged, no key |
| 8 | a replay-on record without the key against one with it | mismatch on `identity.config.flags` |
| kit | tests/tools/test_replay_digest_kit.py | a null `TICK_END` hash voids the cell; the RUN_START count rule of plan A4, if approved |

The 201-tick tests take real time; I will report their duration and mark them as the neighbouring real-world tests are marked.

## 2. Existing tests to edit

No assertion is removed or loosened. Each edit is listed for approval.

| File | Edit |
|---|---|
| test_canonical_digest_equals_reference.py | its kernel helper sets the switch on (14 reds). `test_the_kernels_own_tick_end_digest_is_the_reference_digest` also filters on `TICK_END`, keeps `== 12`, and asserts one RUN_START equal to the reference (plan A2) |
| test_kernel_digest_via_scheduler.py | the two computed-at-tick-1 tests set the switch on |
| test_replay_chunks_are_reproducible.py | `_Run` sets the switch on; assert no null in `tick_end_hashes`. Add one switch-off pair: byte-equal chunks, each with one computed RUN_START |
| test_hash_scheduler.py | no edit expected (passed under the emulation); re-checked on the real change |
| tests/tools/test_hash_callsite_inventory.py:208 | approved: expect `replay_digest` in `Kernel._phase_persistence` and `run_start_digest` in `Kernel._emit_run_start`; shutdown and fingerprint asserts unchanged. It is a 17th existing-test red that the emulation could not show (it kept the direct call); named so in the PR. Plus one new prefilter test |

## 3. Executed evidence, not a unit test

- **AC3 and AC4, base against branch:** the probe (hc_probe.py) on the merge base (an export under /data) and on the branch, 2 worlds, seed 42, 201 ticks: switch-on `TICK_END` equal at every tick; final hash equal across base, off and on. Result lines go into stored artifacts as .md or .jsonl (.json is gitignored there). Any difference: stop and report.
- **AC7:** one gate cell (crowded_frontier s46, audit), base against new, byte-identical gate metrics and final hash. Needs its own run GO; not run before it.

## 4. Regression run

The same six sets as investigation.md section 1, same limits, compared test for test against the baseline there. Expected: only new tests added; the baseline's 3 failures and 1 error unchanged. Then the pre-push set: tests/unit/<area> for each touched area, tests/static, tests/architecture, whole tests/tools, `make docs-registry` and all views, `hash_callsite_inventory.py --check`, `make code-health`, import contracts last on the committed tree.
