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

## Found by the host run (added after implementation)

- Without renewal (as on main) the unbroken fight continues past the report's end: control last blows 476 (guard against wolf) and 421 (wolf against spider). The side reason ends about tick 302, but a hit keeps the pair permitted for the engagement hold (21 ticks) and each blow restarts it. So the loss on main is not a dropped fight: the defender does not take the fight up again when the attacker comes back.
- After a break longer than the hold, predation or a held report can still permit. A sighting alone permits nothing. A control therefore needs a pair with no predation in either direction; a meat eater can eat every body that is edible, so the attacker is a slime (`amorphous_body`: `diet: []`, `edible_as: []`).
