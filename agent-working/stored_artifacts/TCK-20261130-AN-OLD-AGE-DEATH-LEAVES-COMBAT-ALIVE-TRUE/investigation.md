---
status: active
layer: combat
authority: P2
audience: agent
artifact_type: investigation
ticket_id: TCK-20261130-AN-OLD-AGE-DEATH-LEAVES-COMBAT-ALIVE-TRUE
phase: open
date: 2026-12-25
tags: []
---

# Investigation

Repro before the fix (on main 3f40724c9 by reading; the scenario was written first and run only with the fix): `LifecycleSystem._apply_death` wrote `active` False and the death record, never the combat update.

## Who reads `combat.alive`, for an old-age death
Read from code, nothing run.
- Changes wanted: a corpse with the meat (`apply_plan`); no passive heal or drain; `body_died` and so the chronicle and `total_deaths`; guild seat, lodging bed and job slot free; no grouping or targeting of the body; no bond for a dead parent; debts owed to a dead creditor dropped; living-only views and counts leave it out; the body can rise and its meat can be eaten.
- No double count: the death ledger keys on the record, the run ledger on the alive flip, the death tally on a seen-set.
- Unchanged: readers that also check `active` or use the living index, and XP (kill only).

## Ties
`LifecyclePatch` already clears a passive cause when `death_reason` differs, so old age plus the fatal drain records `OLD_AGE` alone. `KILL` overrides old age; `DEFEAT`, hazard and starvation on the same tick do not (limits line).
