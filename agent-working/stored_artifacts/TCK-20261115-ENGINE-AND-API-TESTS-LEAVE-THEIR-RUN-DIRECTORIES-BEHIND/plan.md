---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261115-ENGINE-AND-API-TESTS-LEAVE-THEIR-RUN-DIRECTORIES-BEHIND
artifact_type: plan
date: 2026-12-24
tags: []
---

# Plan

Written at close (2026-12-24), from the recorded runs; not written before the code.

1. Root `tests/conftest.py`: patch once per process so a kernel that draws its own run id (`run_id` not given) writes under a pytest temp folder, at session, module and test scope; the folder is removed when the scope ends.
2. Keep as they are: a kernel with an explicit `run_id`, a repository that names its own `base_dir`, and tests marked `real_data_runs`.
3. Mark the two tests that check `data/runs` on purpose; remove the one explicit-id folder a feature-flag test left.

Not covered: a kernel in a subprocess, and one with observability off.
