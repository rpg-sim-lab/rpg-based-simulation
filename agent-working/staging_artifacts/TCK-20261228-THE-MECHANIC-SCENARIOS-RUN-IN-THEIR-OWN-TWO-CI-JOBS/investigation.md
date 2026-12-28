---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261228-THE-MECHANIC-SCENARIOS-RUN-IN-THEIR-OWN-TWO-CI-JOBS
artifact_type: investigation
date: 2026-12-28
tags: [testing]
---

# Investigation

- Finished runs of the job on main, 2026-12-27 and 28: the scenarios took 401 to 705 s, the perf, certification and arena step 93 to 140 s. The run that was cut: 742 and 145 s. Both steps are slower together on a slow runner, so nothing hangs.
- The scenarios grew: seven new or longer files since e674c1aae, one of 329 lines.
- `scenario-lane` already runs the same tests, only when `perf-cert-arena` does not. It runs them one after the other and has no limit.
- Every path that starts `perf-cert-arena` (PERF_RE) also starts the scenario classifier: `src/`, `Makefile`, `pyproject.toml`, `uv.lock` and the workflow are triggers; `tests/perf`, `tests/certification` and `tests/arena` are unknown paths, which run it. Dropping "perf covers it" therefore changes no path.
