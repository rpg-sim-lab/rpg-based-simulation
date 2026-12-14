---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261214-THE-FACTION-PILLAR-GIVES-NO-SCORE-IN-URBAN-POLITICAL-AFTER-THE-DAY-NIGHT-CHANGE
phase: done
date: 2026-12-14
tags: []
artifact_type: investigation
---

# Investigation

Written at close, from the kept run outputs and the trace.

The finding and its tables are the ticket's Completion Summary.

## Method
Stdlib read of `rows.jsonl`, `offsets.jsonl` and each run's `quality_scores.jsonl` for the 2 FACTION keys and the 22 held rows, both stamps. No new simulation.

## Trace files (kit kept off main)
- `/mnt/data2/rpg-measure/faction-trace/held_trace.py` sha256 `6d5cca7c8c94848d857ec0bf70a925ef2f8a3d222b1c732c27e1aa36f457c32e`
- `/mnt/data2/rpg-measure/faction-trace/held_trace.out` sha256 `5f28dc01b51a283cbf521eed3086562f1f6aa328d63f3434d45c9f88cde99296`
