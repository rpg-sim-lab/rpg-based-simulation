---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261222-THE-TWO-SLOW-CI-UNIT-JOBS-RUN-IN-PARALLEL-AND-TESTS-DO-NOT-SLEEP-OUT-THE-TICK-BUDGET
phase: done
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

## Proof Plan
Written at close (2026-12-22): the table above is the plan as made; this section states it in the required fields. No Bible section or parity-ledger entry applies (no behaviour change); the oracle is the ticket's acceptance criterion (owner #1093 7946559057).

| AC | level | proof kind | oracle source | expected effect | selected commands |
|---|---|---|---|---|---|
| AC1, AC2 | CI job | differential (serial vs parallel) | ticket AC1, AC2 | five green runs, serial counts | `gh workflow run` (test.yml), then re-runs of the two unit jobs |
| AC3 | unit | regression (deliberate breaks) | ticket AC3 | each break fails its guarding assertion | host job q260: pytest on the four changed `data/runs` test files |
| AC4 | unit | inspection of assertions | ticket AC4 | no timing assertion removed or changed | grep over the `lodging_kernel` importers and the scenario test |
| AC5 | architecture guard | regression | ticket AC5 | the tests that read test.yml pass | CI Tools and Architecture jobs |
| AC6 | CI job | measurement | ticket AC6 | times before and after | job durations of the runs above |
