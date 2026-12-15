---
status: active
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261215-TRACE-THE-FIVE-SIMQ-CELLS-THE-HELD-PURSUIT-FIX-MOVED-WITHOUT-A-TRACE
phase: inprogress
date: 2026-12-15
tags: [simulation-quality, combat]
---

# Plan: trace the five SimQ cells

1. One kit (/mnt/data2/rpg-measure/trace-cells/trace_cells_v1.sh, rpg-planner approves it in the host queue): the three anchor runs that hold the five cells (urban s123 500t, urban s42 1000t, crowded s123 200t), each run at the #1139 merge commit 9e5e06b1d and at its parent 62efea1f8 (src/ and data/ equal b18564299, q44's base). The run is `tools.calibrate_simq --audit-mode`, the same as the audit1 run behind the SimQ cells.
2. trace_cell.py (read-only) keeps a per-tick snapshot of every body (alive, position, hp, task, target, reason, stale_ticks, approach), the raw events (killer ids), and, on the merge arm, the held-pursuit wakes and the AWAIT_QUARRY draws.
3. analyze_cells.py (reads only) checks the q44 arms may be reused (scored events identical), then per cell gives the first diverging tick and body, the first differing raw event, kills with killers, and pillar deltas.
4. Per cell, one cause with a label (traced / partly traced / untraced) and a re-anchor-or-HOLD recommendation, checked against the three known follow-up tickets. No src change.
