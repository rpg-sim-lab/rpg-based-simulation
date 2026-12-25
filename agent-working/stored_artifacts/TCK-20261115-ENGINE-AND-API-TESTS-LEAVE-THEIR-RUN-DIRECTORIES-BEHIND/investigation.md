---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261115-ENGINE-AND-API-TESTS-LEAVE-THEIR-RUN-DIRECTORIES-BEHIND
artifact_type: investigation
date: 2026-12-24
tags: []
---

# Investigation

Written at close (2026-12-24), from the recorded runs; not written before the code.

- First pass (`-m "not slow"`, serial, `tests/unit/engine`, `tests/api`, `tests/integration/scenarios`, fresh archive of main 48bcada27): 352 new `data/runs` folders, about 249 MB; 2756 passed, 2 failed (the restore equality tests, TCK-20261224-THE-RESTORE-EQUALITY-TEST-DOES-NOT-DEPEND-ON-HOST-PRESSURE).
- By `scenario_name`: PROD_SMALL 133, lodging 89, differentiation-test 24, test 23, test_scenario 22, cadence_test 15, cli_default 12, the other twelve names 34.
- The three generic names, by producing file: PROD_SMALL mostly `tests/unit/engine/test_held_pursuit_redecided.py` (101 of 133), the rest 1 to 6 per file across unit/engine, api and scenarios; test: `tests/api/test_scenario_runtime_api.py` 17, `test_kernel_feature_flags_propagation.py` 4, `test_hash_scheduler.py` 2; PROD_DEFAULT: `test_cors_config.py` 2, `test_health_liveness.py` 1, `test_paged_logic.py` 1.
- With that many producers, a per-test fix does not hold for the next test written. The root conftest already redirected the output of kernels on a mocked rng; a default run id is the same kind of output nobody names.
