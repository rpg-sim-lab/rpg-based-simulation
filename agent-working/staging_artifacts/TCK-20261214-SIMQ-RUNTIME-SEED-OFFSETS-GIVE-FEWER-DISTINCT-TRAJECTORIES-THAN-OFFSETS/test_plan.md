---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261214-SIMQ-RUNTIME-SEED-OFFSETS-GIVE-FEWER-DISTINCT-TRAJECTORIES-THAN-OFFSETS
artifact_type: test_plan
phase: inprogress
date: 2026-12-14
tags: [simulation-quality, calibration, corpus]
---

# Test plan

No code under `src/`, `tools/` or `tests/` changes, so there is no new test. The checks are on the measurement:

- mypy on the kit's two Python files before any cell.
- Every cell's `end_state_hash` equals the kept row's at the same sha (648 of 648), which also shows the wrappers did not change the run.
- Every cell exits 0; the eight runs of a key have the same tick count.
