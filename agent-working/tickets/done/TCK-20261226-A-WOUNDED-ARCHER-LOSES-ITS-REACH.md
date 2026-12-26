---
status: historical
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261226-A-WOUNDED-ARCHER-LOSES-ITS-REACH
phase: done
date: 2026-12-26
tags: [combat, determinism]
---

# TCK-20261226-A-WOUNDED-ARCHER-LOSES-ITS-REACH

## Title
A wounded archer loses its reach

## Status
DONE

## Tier
standard

## Type
bug

## Priority
P1

## Route
R2

## Estimate
files 14; src 20 lines; layers 2

## Request Summary
Dispatched by rpg-planner. The derived-stat recompute (a wound, a level, an equipment change) starts attack range from 1, so a body whose profile declares a longer reach loses it on its first recompute and walks up to hit.

## Scope
One field `CombatComponent.base_range`, written at spawn beside `base_atk`; the recompute starts from it instead of 1. A broken or missing weapon gives the own reach; a worn weapon replaces it only while worn. Hashed only when it is not 1.

## Out of Scope
`base_move_cost` and the step-cost formula; carrying reach across campaign episodes; parity ledger (at the milestone).

## Acceptance Criteria
- [x] `base_range` is written at spawn on every path that writes `base_atk` (`V2EntityBuilder.build`, the one writer).
- [x] The recompute starts from `base_range`; checkpoint fill, canonical dict and read-only view carry it.
- [x] Real-kernel scene, two kinds: a wounded archer shoots from where it stands; the control walks up; a level change keeps reach (passed, q818).
- [x] Unit tests including take-off and broken weapon pass (q818).
- [x] Existing tests pass, with the three shape pins updated (q818).

## Related Tickets
TCK-20260921-STATS-DIRTY-RECALC-DISCARDS-SPECIES-BASE-STATS (the base terms; PROG-127).

## Related Docs
docs/mechanics/01_entity_anatomy.md, docs/mechanics/02_combat_laws.md, docs/core/state.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261226-A-WOUNDED-ARCHER-LOSES-ITS-REACH/

## Related Code Areas
src/core/state.py, src/core/builder.py, src/progression/leveling.py, src/engine/apply.py

## Assumptions / Open Questions
Settled by rpg-planner (2026-12-26): the three shape pins name the new field (`test_checkpoint_group_fields.py`, `test_species_base_stats_preserved.py`, `test_fight_record.py`); none is weakened. An old checkpoint reads reach 1. A campaign survivor rebuild already leaves out all base terms: a limit line only, no ticket, no carry-forward field.

Spawn paths outside the compiler (`ArchetypeEntityFactory.build_entity` for live spawns, `build_newborn` for births) both call `spawn_combat_stats_are_final()`, so they record `base_range`; one unit row each.

## Durable state, lifecycle and clocks
`CombatComponent.base_range: int = 1`, the last field. One writer at spawn (`_with_residual_base_terms`), never mutated, lives and dies with the body, no clock. Read by one function (`recalculate_combat_stats`). Checkpoint: `FIELD_RULES` row, fill 1. Hash: omitted at 1.

## Problem
`recalculate_combat_stats` (`src/progression/leveling.py:44`) started `range` at 1. The first wound or level of an archer overwrites its spawned reach.

## Approach
The spawn helper that records the base terms also records the spawned reach; the recompute starts from it. Left out: reach across campaign episodes, and `Move_Cost`, which a spawned body still holds at the default until its first recompute.

## Revert Path
Revert the commit. A checkpoint saved with the field would then be refused (unknown field), so restore from one saved before.

## Implementation Notes
- `CombatComponent.base_range` and its omitted-at-1 canonical key (`src/core/state.py`); set in `_with_residual_base_terms` (`src/core/builder.py`). Every compile/spawn path that records base terms goes through it (compiler, both archetype factory paths, world entity spawner, generator).
- `base_range` parameter on `recalculate_combat_stats` and `get_effective_stats`; `apply.py` passes the body's.
- `FIELD_RULES` row for old checkpoints.
- Other writers of `combat.range`: the builder's `attack_range`, `apply.py`'s recompute, `survivor_rebuild._recomputed_combat` (unchanged: it builds from a body with no recorded reach). Views (`state_presenter`) read `range` only.
- PR body: reach over 1 in archetype data: 9 of 30 (goblin_archer 3, apprentice_mage 3, forest_ranger 3, spirit_guardian 2, dragon_cult_champion 3, lizardfolk_shaman 3, arcane_mage 3, moon_cult_sorcerer 3, dwarven_hunter 3).
- No divergence entry: the Bible does not state a reach of 1 on recompute.
- PR body: "Design-fit: FIT (rpg-planner). Durable, one writer at spawn, survives, same shape as the four base values beside it, read by one function; no kind in it." PR body note: archers become more dangerous (they keep their reach after a first wound or level). Watch: goblin archer kills.

## Test Summary
Result: new 17 passed, edited 68 passed, unit/progression 264 passed, unit/engine 2939 passed (3 skipped), architecture 406 passed, 0 failures (job q818 on 5dcd89742, before the last merge of origin/main; CI covers the merge).
Code health, import contracts, mypy gate and mypy and mechanism registry/atlas/capabilities/wiring checks OK. Kit: /mnt/data2/rpg-measure/goal-sweep/help_values/archer_reach_kit_v2.sh.

## Files Changed
- src/core/state.py
- src/core/builder.py
- src/progression/leveling.py
- src/engine/rpg_depth.py
- src/engine/apply.py
- src/engine/checkpoint_fields.py
- docs/mechanics/01_entity_anatomy.md
- docs/mechanics/02_combat_laws.md
- docs/core/state.md
- tests/mechanic_scenarios/test_a_wounded_archer_keeps_its_reach.py
- tests/unit/progression/test_own_reach_survives_a_recompute.py
- tests/unit/engine/test_checkpoint_group_fields.py
- tests/unit/progression/test_species_base_stats_preserved.py
- tests/unit/engine/test_fight_record.py
- agent-working/tickets/done/TCK-20261226-A-WOUNDED-ARCHER-LOSES-ITS-REACH.md
- agent-working/stored_artifacts/TCK-20261226-A-WOUNDED-ARCHER-LOSES-ITS-REACH/investigation.md
- agent-working/stored_artifacts/TCK-20261226-A-WOUNDED-ARCHER-LOSES-ITS-REACH/plan.md
- agent-working/stored_artifacts/TCK-20261226-A-WOUNDED-ARCHER-LOSES-ITS-REACH/test_plan.md

## Completion Summary
The body's own reach is recorded at spawn (compiler, live spawns, births) and survives every derived-stat recompute, so a wounded or levelled archer keeps its reach and shoots. The new and edited tests and the progression, engine and architecture suites passed (q818).

Known gap: an old checkpoint reads base_range 1.
Known gap: a campaign survivor rebuilds without base terms.
Known gap: a spawned body's step cost 10.0 is just not yet recomputed.
