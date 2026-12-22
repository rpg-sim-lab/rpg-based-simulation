---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261222-THE-TWO-SLOW-CI-UNIT-JOBS-RUN-IN-PARALLEL-AND-TESTS-DO-NOT-SLEEP-OUT-THE-TICK-BUDGET
phase: inprogress
date: 2026-12-22
tags: [testing, delivery, performance]
---

# Test plan

| AC | Check |
|---|---|
| AC1 | 5 green parallel runs per job on one head SHA |
| AC2 | pass/skip counts of each parallel run equal the commit 1 serial run |
| AC3 replay | break: a run-dependent value in one chunk -> byte equality fails |
| AC3 audit | break: the audit run changes state -> hash equality fails |
| AC3 kernel output | break: the kernel writes its run folder into the real data/runs -> fails |
| AC3 perf | break: the replay writer is rooted at the run's data/runs folder -> fails |
| AC4 | list the assertions of the lodging users and the scenario test; none removed or changed |
| AC5 | the tests that read test.yml run in the CI tools and architecture jobs |
| AC6 | job times from the same runs, in the PR body |
