---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261225-TESTS-THAT-COMPARE-TWO-KERNELS-DO-NOT-DEPEND-ON-THE-LOAD-OF-THE-MACHINE
artifact_type: plan
date: 2026-12-25
tags: []
---

# Plan

Written at close (2026-12-25).

1. Pass `audit_mode` to both kernels in each comparison where the clock can act.
2. Slow the second kernel with `tests/helpers/slow_clock.py` so the proof needs no busy machine.
3. Add a control per changed comparison: a planted or real state difference must turn it red.
4. Build each dirty-parity kernel its own initial state from equal seeds.
5. Leave a comparison unchanged where neither path can act, and record the reason.
6. Tests only; no `src/` change.
