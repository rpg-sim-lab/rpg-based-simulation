---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261225-TESTS-THAT-COMPARE-TWO-KERNELS-DO-NOT-DEPEND-ON-THE-LOAD-OF-THE-MACHINE
artifact_type: investigation
date: 2026-12-25
tags: []
---

# Investigation

Written at close (2026-12-25).

- The governor mode comes from the previous tick's measured milliseconds (`src/engine/signal_source.py:60`), and `PhaseBudgetGovernor` reads the previous tick's locomotion milliseconds (`src/engine/phase_governor.py:112`). Both were read in the code. A slow kernel can therefore diverge from a fast one.
- `audit_mode` zeroes the signals both read (`docs/engine/deterministic_execution.md`).
- The measurements at load 7 are in the ticket's Request Summary (codebase-implementer, ubuntu).
- The per-file reading of the other two-kernel comparisons is in the ticket's Implementation Notes.
- `test_dirty_parity` shared one initial state object between its two kernels; the full-scan flag reached the optimized kernel's first tick.
