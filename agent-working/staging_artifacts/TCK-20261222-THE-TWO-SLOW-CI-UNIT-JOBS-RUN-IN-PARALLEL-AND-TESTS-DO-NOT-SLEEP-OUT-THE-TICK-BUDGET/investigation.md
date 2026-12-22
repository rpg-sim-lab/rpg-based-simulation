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

# Investigation

Measurements: main-checkout `.claude/handover/testing-implementer-2.ci-unit-job-times.md` (probe run 51025792738).

- Reds under xdist (core): replay chunk tests (fixed run id), access audit (shared `crowded_frontier_42_off`), kernel-output test (diffs all of data/runs). Perf contract test has the same diff, not seen failing.
- Search of both jobs' paths (grep for fixed run ids, `rmtree`, `build_kernel`; inspected, not run): the other data/runs ids are used by one test each, carry the pid, or are parametrized distinctly. Extra findings are plan items 5 and 6. Other fixtures use `tmp_path` or `mkdtemp`.
- `lodging_kernel` is imported by 16 test files (14 in `unit/engine`, one in `unit/strategic`, one in `unit/tactical`), not 7 as the ticket says.
- `no_frame_pacing` in the kernel: skips the sleep and its `gc.collect(0)` (kernel.py:461) and is recorded in the run conditions (kernel.py:213).
- No timing assertion found (grep) in the lodging users or the scenario service test.
