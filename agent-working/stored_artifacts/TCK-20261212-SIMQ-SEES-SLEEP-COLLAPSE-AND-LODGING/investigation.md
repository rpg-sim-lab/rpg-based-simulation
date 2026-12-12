---
status: historical
artifact_type: investigation
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261212-SIMQ-SEES-SLEEP-COLLAPSE-AND-LODGING
phase: done
date: 2026-12-12
tags: []
---

# Investigation (written at close from the session's work)

- No scorer or ledger read sleep, collapse, lodging or a refused rest (SimQ audit, and a grep of `src/observability` on eb424007a).
- `sleep_debt.is_asleep` is the engine's own test; a collapse is a held SLEEP task carrying `COLLAPSE_FLAG`; a rest refused at first execution carries `NO_BED_FREE` on the body's update.
- A bed claim refused at settlement (`lodging._refused`) carries no typed reason, so it cannot be counted without an engine change; ruled out of this slice.
- `kind_group` merges human, elf, dwarf, goblin, orc, lizardfolk and troll (meat+plant+prepared), dragonkin, spider and wolf (meat), and slime, spirit and undead (none), so the counts are keyed by species.
- The review found three numbers that would have been wrong: `hit` and `hunger` must be read from the body before the tick (the wake is decided on it, and the meal of the same tick lowers hunger); a refused arrival at an inn carries no `NO_BED_FREE`.
