---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261224-A-DEFENDER-THAT-IS-WINNING-DROPS-THE-FIGHT-WHEN-ITS-REPORT-RUNS-OUT
artifact_type: plan
tags: [cognition, combat]
---

# Plan

1. `src/engine/danger_reports.py`, `_reports_after`: before the end check, renew `last_tick` of a held report with a `source_id` when a hit landed either way between holder and source (`_hit_between`). Nothing else changes: `_learnt`, merge, eviction, the 300.
2. Unit rows and one real-kernel scenario file (see test plan).
3. CONFLICT-03 evidence line. Chapter 04 and the divergence entry wait for PR #1405; their text is in the ticket.

## Durable state, lifecycle and clocks
No new field or record. `DangerReport.last_tick` moves; `DangerReportPhase` stays the one writer; the clock is the existing 300-tick memory.

## Deviations
- The main real-kernel scenario is now the attacker leaving and coming back (rpg-planner's ruling 2026-12-26); the unbroken fight stays as a row without a control. No source change.
