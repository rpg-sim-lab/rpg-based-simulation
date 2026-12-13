---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261208-THE-DAILY-RPG-GATE-REPORTS-GOAL-VARIETY-PER-WORLD
artifact_type: plan
phase: done
date: 2026-12-12
tags: [testing, cognition]
---

# plan for TCK-20261208-THE-DAILY-RPG-GATE-REPORTS-GOAL-VARIETY-PER-WORLD

1. `tools/test_architecture/rpg_gate_cognition.py`: `shard` (measure the lowest seed) and `diff` (compare, post on change).
2. `rpg-gate-report.yml`: `--keep-runs`, a shard step and artifact, a download and a diff step before the verdict, all `continue-on-error`.
3. One `workflow_dispatch` on the branch (testing-planner decides it); its metrics become `rpg_gate_cognition_baseline/<world>.json`; rpg-planner reviews provenance.
