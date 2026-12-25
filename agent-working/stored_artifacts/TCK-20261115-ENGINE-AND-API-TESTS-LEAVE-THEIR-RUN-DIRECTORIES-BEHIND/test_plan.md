---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261115-ENGINE-AND-API-TESTS-LEAVE-THEIR-RUN-DIRECTORIES-BEHIND
artifact_type: test_plan
date: 2026-12-24
tags: []
---

# Test plan

Written at close (2026-12-24), from the recorded runs; not written before the code.

| Criterion | Check |
|---|---|
| 1, 2 | one serial and one `-n 2 --dist loadgroup` pass of the three directories, each in a fresh archive, recording every new `data/runs` entry and the test that made it |
| 3 | diff read: no existing assertion changed; `tests/unit/engine/test_kernel_run_output_stays_out_of_data_runs.py` gains a default-id test and an explicit-id-after-default test |

No standing guard test on the whole suite: the two new tests cover the redirect's two sides.
