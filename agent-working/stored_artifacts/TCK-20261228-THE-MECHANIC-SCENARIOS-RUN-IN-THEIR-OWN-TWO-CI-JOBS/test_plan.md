---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261228-THE-MECHANIC-SCENARIOS-RUN-IN-THEIR-OWN-TWO-CI-JOBS
artifact_type: test_plan
date: 2026-12-28
tags: [testing]
---

# Test plan

| AC | Test |
|---|---|
| 1 | run the step's own file selection for both halves on the real tree: together every `test_*.py` once, none twice, both non-empty; an extra file in a temporary tree lands in exactly one half |
| 2 | the existing table of changed paths: the scenario job runs exactly where it said True, and the perf job no longer names the scenarios |
| 3 | testing-planner reads the times on the PR |
| 4 | shape test: `perf-cert-arena` 15, `scenario-lane` 15 |
| 5 | close check: the scenario job's own success, failure and path skip; lane forecast for a `src/` change says both jobs run |

Also every test file that names a changed module or job, and all of `tests/static/test_ci_*`.
