---
status: historical
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261224-A-DEFENDER-THAT-IS-WINNING-DROPS-THE-FIGHT-WHEN-ITS-REPORT-RUNS-OUT
artifact_type: investigation
tags: [cognition, combat]
---

# Investigation

Read in the code at `19770e06f`; nothing was run.

- `DangerReportPhase` is the one writer of `MemoryModel.dangers` and runs after the tick's combat.
- `_end_cause` checks `tick - last_tick > danger_report_forget_ticks` first, before the sleep check, and before the tick's attacks are read in `_reports_after`.
- `_learnt` returns None for the victim and every attacker, so a defender's own hits and wounds never refreshed its report.
- `_attacks` already gives one entry per victim with every attacker of the tick; it is reused, so a refused blow or a hazard is not a hit.
- `_age_key` reads `last_tick`, so a renewed report is evicted later. `has_new_report` reads `first_tick`, so renewal wakes nobody. `report_target_id` does not use `last_tick`.
- The step B plan's scenario C needs no company rule. Its under-half-health row holds on this base only with a one band gap when whole (win 2.2 against 0.55 level).
