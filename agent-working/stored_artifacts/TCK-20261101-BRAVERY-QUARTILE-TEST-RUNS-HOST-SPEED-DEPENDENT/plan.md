---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261101-BRAVERY-QUARTILE-TEST-RUNS-HOST-SPEED-DEPENDENT
phase: open
date: 2026-12-16
tags: []
artifact_type: plan
---

# Plan (written at close, 2026-12-16; dispatch by rpg-planner 2026-12-15 was the approved plan)

1. Build the Kernel in `test_bravery_quartile_combat_rate_2x`'s per-seed runner with `PinnedNormalGovernor` (shared helper) and `LocalSequentialExecutor`, and assert `kernel._signals_zeroed` (AC1).
2. Prove host independence: the same per-seed counts idle, twice under load and with a different `PYTHONHASHSEED` (AC2).
3. Read the deterministic ratio (AC3): at or above 1.5x remove the known-red entry in the same change; below it, STOP and report (no floor change).
4. Run the slow tests of the touched domain (tests/integration/scenarios) and tests/architecture plus the known-reds unit tests before the push (#1093 7709730784).

Out of scope, kept: the 1.5x floor, any src/ change, the wider sweep of tests that use neither the pinned governor nor audit_mode.
