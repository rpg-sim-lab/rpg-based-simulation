---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261217-TWO-TESTS-FAIL-ONLY-IN-FULL-PARALLEL-GROUP-RUNS
artifact_type: test_plan
tags: [testing]
---

# Test plan — TCK-20261217-TWO-TESTS-FAIL-ONLY-IN-FULL-PARALLEL-GROUP-RUNS

Written at close (2026-12-24) from the ticket and the job outputs; the plan itself went to testing-planner by message.

No behaviour is added; the runs are in the ticket's Test Summary.

## Proof Plan
- level: integration and unit tests through the real kernel
- proof kind: reproduction with controls (foreign folder; hash seeds; group order)
- oracle source: the q75 group-run failure and the test's own asserts
- expected effect: the data/runs test passes with another worker's folder present; V5 stays green and prints its row if it fails
- selected commands: the V5 test alone and in the gw0 order with `-p no:xdist -m "not extra_slow" tests/integration`
