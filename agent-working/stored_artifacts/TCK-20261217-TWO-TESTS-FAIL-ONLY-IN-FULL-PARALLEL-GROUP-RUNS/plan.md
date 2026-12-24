---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261217-TWO-TESTS-FAIL-ONLY-IN-FULL-PARALLEL-GROUP-RUNS
artifact_type: plan
tags: [testing]
---

# Plan — TCK-20261217-TWO-TESTS-FAIL-ONLY-IN-FULL-PARALLEL-GROUP-RUNS

Written at close (2026-12-24) from the ticket and the job outputs; the plan itself went to testing-planner by message.

1. Reproduce each red in the order of the failing group run, without `-n 2` on the host (planner).
2. data/runs test: add a foreign run folder at Kernel.shutdown and compare the pre-#1227 test with the current one.
3. V5: run the test alone over hash seeds and in the gw0 order, with a per-tick trace of the forced bodies.
4. Change only test files; a V5 cause outside them goes to rpg-planner.
