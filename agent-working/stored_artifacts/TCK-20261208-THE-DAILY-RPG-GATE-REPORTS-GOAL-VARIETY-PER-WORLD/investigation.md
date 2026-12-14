---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261208-THE-DAILY-RPG-GATE-REPORTS-GOAL-VARIETY-PER-WORLD
artifact_type: investigation
phase: done
date: 2026-12-12
tags: [testing, cognition]
---

# investigation for TCK-20261208-THE-DAILY-RPG-GATE-REPORTS-GOAL-VARIETY-PER-WORLD

## Findings (source read)
- `rpg_gate_run.build_kernel` passes no `no_replay` flag; `engine/policy.py` NORMAL has `replay_allowed=True`; `ReplayManager` writes chunks and `manifest.json` under `data/runs/<run_id>`.
- `rpg_gate_harness.run_one` removes that directory unless `--keep-runs`. `harness_hash` covers the harness and child sources.
- A 5000-tick replay measured on 12-08 is 266 to 400 MB per run, with 0 dropped events.
- `cognition_metrics` reads one replay directory, is standard library only and byte-deterministic.
- Gate artifacts download from the dev host, so the dispatch's metrics can become the stored baselines.
