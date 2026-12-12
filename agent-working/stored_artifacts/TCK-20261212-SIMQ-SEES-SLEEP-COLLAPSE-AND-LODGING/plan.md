---
status: historical
artifact_type: plan
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261212-SIMQ-SEES-SLEEP-COLLAPSE-AND-LODGING
phase: done
date: 2026-12-12
tags: []
---

# Plan (approved by rpg-planner 2026-12-12; written at close)

Slice 1: a read-only `SleepLedger` beside `RunLedger` in the event recorder; six transition events (unscored); per-species counts from the state in `sleep_ledger_tally`, so sampling cannot lose them; longest sleep per body and day; main-sleep start hour.
The engine's sleep tests are reached through `Kernel.sleep_rules` (the architecture boundary rule).
Later, not in this change: the gate row (bed it can use = the engine's admission test), and the share of sleep inside the kind's clock window (needs the day/night change).
