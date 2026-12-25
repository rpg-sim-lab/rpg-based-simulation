---
status: active
layer: testing
authority: P2
artifact_type: plan
audience: agent
ticket_id: TCK-20261225-THE-DAILY-BATCH-MEASURES-WHAT-THE-LAND-AND-THE-TOWNS-HAVE-LEFT
date: 2026-12-25
tags: [testing]
---

# Plan: TCK-20261225-THE-DAILY-BATCH-MEASURES-WHAT-THE-LAND-AND-THE-TOWNS-HAVE-LEFT

1. `tools/test_architecture/nightly_batch_land_towns.py`: compile the start world, carry the replay forward, refuse the run when the carried values are
   not the final ones or a tick is missing, and give the three numbers with their counts.
2. `nightly_batch_metrics.compute` adds the block to the cell; the settings go in the batch's `config.yaml`.
3. Runbook section.

The replay is read a second time, apart from the repeated-moves check, so that a failure of one leaves the other's number.
`rpg_gate_run.py`, `rpg_gate_harness.py`, `kernel_pinning.py`, `src/`, `data/` and `config/` are not edited.
