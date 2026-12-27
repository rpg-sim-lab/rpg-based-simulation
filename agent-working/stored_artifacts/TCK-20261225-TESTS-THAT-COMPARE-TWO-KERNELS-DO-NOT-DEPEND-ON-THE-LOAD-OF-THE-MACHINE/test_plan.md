---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261225-TESTS-THAT-COMPARE-TWO-KERNELS-DO-NOT-DEPEND-ON-THE-LOAD-OF-THE-MACHINE
artifact_type: test_plan
date: 2026-12-25
tags: []
---

# Test plan

Written at close (2026-12-25).

## Proof Plan

| AC | level | proof kind | oracle source | expected effect | selected commands |
|---|---|---|---|---|---|
| 1 | integration / perf | differential with a slowed second kernel | `docs/engine/deterministic_execution.md` (`audit_mode`) | Before the change `test_1000_tick_determinism` and `test_dirty_set_vs_full_scan_parity` fail; after it all selected tests pass. The other changed tests passed before too: changed as a precaution, not shown weak. | the command below |
| 2 | integration / unit / perf | planted-difference control | `docs/engine/deterministic_execution.md` (same seed, same final hash) | A planted or real state difference makes the hash comparison differ. | the command below |
| 3 | inspection | source reading | the ticket's scope point 2 | The ticket lists each file with a reason. | none: read the ticket's Implementation Notes |

Command, run as host job q616 (serial, 2G, real kernel) at e20bdce09 (flags: `-m "" -p no:cacheprovider -n 1 -q -rf`):

`pytest tests/integration/kernel/test_long_run_determinism.py tests/unit/kernel/test_worker_equivalence.py tests/integration/kernel/test_determinism_suite.py tests/perf/test_dirty_parity.py tests/unit/tools/test_replay_diff.py tests/unit/core/test_operational_flags.py`

The after run adds `tests/unit/tools/test_scenario_runner_arms_and_pinning.py`; the before run does not include it. Before (audit_mode literals removed in an archive copy): 2 failed, 26 passed. After (the head): 40 passed. Outputs: `/mnt/data2/rpg-measure/testing-branch-scope/two_kernels_v2_e20bdce09584085a7b0072ce30712d0a9c1e8c51/`.
