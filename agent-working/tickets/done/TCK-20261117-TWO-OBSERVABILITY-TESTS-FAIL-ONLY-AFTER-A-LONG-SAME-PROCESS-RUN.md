---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261117-TWO-OBSERVABILITY-TESTS-FAIL-ONLY-AFTER-A-LONG-SAME-PROCESS-RUN
phase: done
date: 2026-11-17
tags: [testing]
---

# TCK-20261117-TWO-OBSERVABILITY-TESTS-FAIL-ONLY-AFTER-A-LONG-SAME-PROCESS-RUN

## Title
Two tests in tests/unit/observability fail only late in one long `-n 1` process and pass alone; find the cause before calling it a state leak

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 2; src 0; layers 0

## Request Summary
Found by lane C (rpg-implementer-3) during the blocker-churn fix's first local run (2026-11-17). The log is /mnt/data2/rpg-measure/blockerchurn/unit_run1.log: `-n 1`, 2113 tests in the lane's own list order, 8 failed, 6 of them explained by the churn fix. The other two:
1. `tests/unit/observability/test_death_ledger.py::test_the_ledger_reads_the_states_and_writes_nothing_back`: `assert {'meat+plant+prepared|COMBAT': 1, 'meat+plant+prepared|HAZARD': 2} == {}`.
2. `tests/unit/observability/test_live_anomaly_worker.py::test_worker_lifecycle_in_process`: `assert 'DEGRADED' == 'RUNNING'`.

Both ran late in the observability directory, after tests/unit/strategic, the engine checkpoint files and the earlier observability files in the same process. Each passes alone, and both passed in the lane's fuller step (1) order (2155 passed, 0 failed). Neither touches code the churn branch changed.

Caution: TCK-20261023-FOUR-TESTS-FAIL-ONLY-IN-A-WIDE-SCOPED-RUN-ORDER-DEPENDENT was filed as a state leak, and the leak framing turned out wrong (there was no leaking test). So this ticket claims only the observed order dependence, not its cause.

## Scope
1. Reproduce from the run 1 order (one `-n 1` process), on a host-free slot.
2. Bisect the preceding tests to the smallest prefix that makes each test fail, or show that the failure is timing or wall-clock dependent rather than ordering.
3. Fix the real cause: test isolation (a fixture reset) if a test leaks, or the code if module or global state survives where it should not. Never weaken or skip either assertion.

## Out of Scope
- The churn fix and its PR.
- Any change to the two assertions' expectations.

## Acceptance Criteria
- AC1 (replaced 2026-12-10, testing-planner's call, reason: the cause is named and the long order is only a carrier): the polluter-then-death-ledger pair passes (tests/tools/test_entity_lifecycle_score.py::TestRealIntegration::test_midrun_spawned_entity_gets_real_metadata, then tests/unit/observability/test_death_ledger.py::test_the_ledger_reads_the_states_and_writes_nothing_back), the death-ledger test passes alone, and its module passes. Was: the 11-17 run 1 order (2113 tests) passes both tests, and so does each test alone.
- The cause is named in this ticket, with the bisect evidence. (Death-ledger half: see the notes below.)
- A regression guard exists if the cause is a shared-state leak. (The module's autouse fixture resets the ledger.)
- Scope narrowed 2026-12-10 to the death-ledger half; the live-worker half moved to TCK-20261207-THE-LIVE-ANOMALY-WORKER-LIFECYCLE-TEST-FAILS-ONLY-INSIDE-A-FULL-UNIT-RUN.

## Related Tickets
- TCK-20261117-A-RESOLVE-BLOCKER-PROJECT-IS-RE-CREATED-EVERY-80-TICKS-AND-STALLS-COOPERATION (where it was found)
- TCK-20261023-FOUR-TESTS-FAIL-ONLY-IN-A-WIDE-SCOPED-RUN-ORDER-DEPENDENT (earlier mis-framing)
- TCK-20260926-LIVE-HEALTH-COUNTER-SHARED-SINGLETON (a prior singleton leak in live health)

## Related Docs
- docs/plans/test_architecture/roadmap.md §4.5 (failure triage)

## Related Stored Artifacts
- /mnt/data2/rpg-measure/blockerchurn/unit_run1.log (on the owner's delete list once this ticket closes)

## Related Code Areas
- tests/unit/observability/test_death_ledger.py, tests/unit/observability/test_live_anomaly_worker.py
- src/observability/ (the death ledger and the live anomaly worker)

## Assumptions / Open Questions
- Unproven reading from lane C: #1 is death-ledger module or global state carried over from an earlier test, and #2 is a worker health state left DEGRADED (timing or shared state).

## Durable state, lifecycle and clocks
N/A: a test fixture reset; no durable state changes.

## Problem
tests/unit/observability/test_death_ledger.py:1 read `RunLedger._deaths`, class state an earlier world-running test in the same process leaves filled, while its fixture reset only `DeathLedger`.

## Approach
The module's autouse fixture calls `RunLedger.reset_run_state()` before and after each test. No src change, no polluter change, no assert change.

## Revert Path
Revert the fixture lines; the test is order-dependent again.

## Implementation Notes
2026-12-10 (testing-implementer; decisions by testing-planner under the owner rules #1045 7580614369, rpg-planner's ruling (b)):
- Cause (death-ledger half): tests/tools/test_entity_lifecycle_score.py::TestRealIntegration::test_midrun_spawned_entity_gets_real_metadata runs a world and leaves RunLedger._deaths == {'none|HAZARD': 1}; the death-ledger test reads RunLedger._deaths directly and its autouse fixture `_clean` resets only DeathLedger, a different class, so it fails when it runs right after that polluter. Evidence: probe run_probe_ledger_worker.sh d2be2cd02630120cf18e584e0b90a1b253493fc96f40f85bc47fbb87c89e8691 at fixed head fd3b5bd46 and old head caea7c340, rpg GO, run started 21:11:25, out /mnt/data2/rpg-measure/order-dependence-bisect/probe_ledger_worker_fd3b5bd46/: a5 (that polluter, then the death-ledger test) "1 failed, 1 passed", failure "assert {'none|HAZARD': 1} == {}"; a9 and a10 in-process (identical on both heads): len and keys of RunLedger._deaths after each test are (0, []) except (1, ["'none|HAZARD'"]) right after that polluter. The SIM_OBS_MODE fix does not decide it.
- Where the fix belongs (rpg-planner, ruling (b), the victim side): RunLedger keeps per-run totals on the class by design and reset_run_state() runs at a run's start, so the polluter is fine; the reader test must reset. Limits line, rpg-planner's, verbatim: "RunLedger holds per-run totals as process-global class state, reset at run start; same-process readers must reset."
- reset_run_state() read: it clears _live, _header_sent, _first_tick, _last_tick, the coin fields, _population, _transfers, _hunger_drops, _diet_breaches, _deaths, _adds, _world_events, _meat, _attacks, the three count helper classes, _behaviour, _perception_samples, _out_of_world and the two example lists, so it covers the field the test checks.
- Worker half: not reproduced in the probe (8 orderings green: alone x3, after the 7 world-running tests on both heads); moved to TCK-20261207-THE-LIVE-ANOMALY-WORKER-LIFECYCLE-TEST-FAILS-ONLY-INSIDE-A-FULL-UNIT-RUN, whose memory-threshold hypothesis fits a flake that did not reproduce.
- Direct readers of RunLedger in tests/ (grep `RunLedger` in tests, list, report-only): tests/unit/observability/test_death_ledger.py (fixed here); with their own resets already: test_run_ledger.py, test_run_ledger_behaviour.py, tests/unit/engine/test_meat_decay_record_and_whole_loot.py, tests/unit/engine/test_no_meat_decay_record_for_a_readded_carcass.py, tests/unit/resource/test_resolver_every_accepted_result_balances.py, tests/unit/world/test_risen.py, tests/simulation_quality/rpg_gate/test_v8_fires.py; reading after a Kernel run the test itself drives (the run's start resets): tests/unit/observability/test_rpg_gate_metrics.py:267, tests/integration/observability/test_v4_counts_a_forbidden_meal_through_the_real_kernel.py:64; not the same thing (RunLedgerRow in tools): tests/unit/tools/test_run_ledger.py. So only test_death_ledger.py needed the change.
- History: the earlier probe and scripts are in TCK-20261208-THE-EXTRACTOR-CHARACTERIZATION-AND-AGENT-ORCHESTRATION-TESTS-FAIL-ONLY-IN-A-LONG-SAME-PROCESS-RUN's notes (stage S9s 7580116693, 7580329147, approvals 7580519255).

Triage 2026-12-04 (testing-planner, ubuntu; queue split #1045 7417082241; read only, nothing run). Run history is from the slow JUnit of 12 tested runs, 45507197194 (11-24) to 47299646558 (12-04, e12635d26): Not re-checked, because reproducing it needs a long single-process run (heavy, and needs the ubuntu lead's GO). Same family as TCK-20261130-TWO-NAVIGATION-TRACKING-TESTS-FAIL-ONLY-AFTER-THE-ENGINE-AND-ARCHITECTURE-CHUNK (a long process, and a test kernel that degrades). Disposition: keep OPEN, and pair it with that ticket for one investigation slot.

12-08 (testing-planner): `test_live_anomaly_worker.py` was red again, in lane A's S2a sweep (one of the 18 reds in the selector's AC5 check, #1045 7506631968). Same family: TCK-20261208-THE-EXTRACTOR-CHARACTERIZATION-AND-AGENT-ORCHESTRATION-TESTS-FAIL-ONLY-IN-A-LONG-SAME-PROCESS-RUN.

## Test Summary
Proof on 587247886, 2026-12-12 15:17 to 15:19, script run_proof_death_ledger.sh (sha256 b2858895d3b769f1696a729cf1a32a9000f18696c1b45f202bded1909bda33ee), rpg-planner's host GO, `-n 1`, out /mnt/data2/rpg-measure/death-ledger-reset/proof_587247886/summary.txt. Six steps, each rc 0: polluter then the death-ledger test (2 passed; red before the fix, probe a5), the test alone (1), its module (11), the other run-ledger modules (33), TestRealIntegration then the module (17), the polluter then both ledger modules (38).

Cleanup (testing-planner): the run's 2 data/runs ids, removed by id: run_1797063480_5169_183626_55b970d4 and run_1797063542_5169_183679_2ad622e2; basetemps /mnt/data2/rpg-measure/ss/pt_1 to pt_6 deleted. rpg-planner had OK'd the patch.


## Files Changed
- tests/unit/observability/test_death_ledger.py
- this ticket and TCK-20261207-THE-LIVE-ANOMALY-WORKER-LIFECYCLE-TEST-FAILS-ONLY-INSIDE-A-FULL-UNIT-RUN (a dated line)


## Completion Summary
The death-ledger test now resets the run ledger it reads, so it no longer depends on test order. The live-worker half stays open in TCK-20261207.
