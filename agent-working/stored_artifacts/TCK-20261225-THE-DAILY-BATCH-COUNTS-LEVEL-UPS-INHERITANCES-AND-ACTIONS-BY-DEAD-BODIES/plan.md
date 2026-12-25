---
status: historical
layer: testing
authority: P2
audience: agent
artifact_type: plan
ticket_id: TCK-20261225-THE-DAILY-BATCH-COUNTS-LEVEL-UPS-INHERITANCES-AND-ACTIONS-BY-DEAD-BODIES
phase: done
date: 2026-12-25
tags: [testing]
---

# Plan: TCK-20261225-THE-DAILY-BATCH-COUNTS-LEVEL-UPS-INHERITANCES-AND-ACTIONS-BY-DEAD-BODIES

1. `tools/test_architecture/nightly_batch_logic.py`: inheritances from the ledger tally; acts after the death tick from the replay (blows, moves) and the cause record (meals, loot); report lines per world beside the reference batch.
2. `nightly_batch_metrics.py` puts the two new fields in each cell; `nightly_batch_compare.py` adds the section. No alarm, no `src/` change.
3. Runbook section "New game logic".

Scope guard: nothing under `src/`, `data/` or `config/`; no new event.
