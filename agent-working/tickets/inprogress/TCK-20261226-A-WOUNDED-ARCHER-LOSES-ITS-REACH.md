---
status: active
layer: combat
authority: P1
audience: agent
ticket_id: TCK-20261226-A-WOUNDED-ARCHER-LOSES-ITS-REACH
phase: open
date: 2026-12-26
tags: [combat, determinism]
---

# TCK-20261226-A-WOUNDED-ARCHER-LOSES-ITS-REACH

## Title
A wounded archer loses its reach

## Status
BLOCKED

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
- [ ] Real-kernel scene, two kinds: a wounded archer shoots from where it stands; the control walks up; a level change keeps reach (written, not run).
- [ ] Unit tests including take-off and broken weapon pass (written, not run).
- [ ] Existing tests pass: three need an edit that awaits a ruling (see Assumptions).

## Related Tickets
TCK-20260921-STATS-DIRTY-RECALC-DISCARDS-SPECIES-BASE-STATS (the base terms; PROG-127).

## Related Docs
docs/mechanics/01_entity_anatomy.md, docs/mechanics/02_combat_laws.md, docs/core/state.md

## Related Stored Artifacts
agent-working/stored_artifacts/TCK-20261226-A-WOUNDED-ARCHER-LOSES-ITS-REACH/

## Related Code Areas
src/core/state.py, src/core/builder.py, src/progression/leveling.py, src/engine/apply.py

## Assumptions / Open Questions
Open, needs rpg-planner: three existing tests pin the shape of `CombatComponent` or `FIELD_RULES` and were NOT edited.
1. `tests/unit/engine/test_checkpoint_group_fields.py`, `test_every_rule_names_its_ruling_and_the_step_is_the_only_caller`: add `"base_range"` to the pinned set of rule field names.
2. `tests/unit/progression/test_species_base_stats_preserved.py`, `test_every_combat_component_field_survives_to_readonly`: add `"base_range"` to `sentinel` (the test says "update sentinel").
3. `tests/unit/engine/test_fight_record.py`, `test_an_older_checkpoint_without_the_field_is_filled_with_none`: the simulated old `__getstate__` must also drop `base_range` (appended after `fight_record`); the assertion is unchanged.

Also open: the checkpoint fill value is 1 (what such a state recomputed from); a campaign survivor is rebuilt with reach 1 (pre-existing, `CarryForward` holds no reach).

## Durable state, lifecycle and clocks
`CombatComponent.base_range: int = 1`, the last field. One writer at spawn (`_with_residual_base_terms`), never mutated, lives and dies with the body, no clock. Read by one function (`recalculate_combat_stats`). Checkpoint: `FIELD_RULES` row, fill 1. Hash: omitted at 1.

## Problem
`recalculate_combat_stats` starts `range` at 1. The first wound or level of an archer overwrites its spawned reach.

## Approach
The spawn helper that records the base terms also records the spawned reach; the recompute starts from it. Left out: reach across campaign episodes, and `Move_Cost`, which a spawned body still holds at the default until its first recompute.

## Revert Path
Revert the commit. A checkpoint saved with the field would then be refused (unknown field), so restore from one saved before.

## Implementation Notes
- `CombatComponent.base_range` and its omitted-at-1 canonical key (`src/core/state.py`); set in `_with_residual_base_terms` (`src/core/builder.py`). Every compile/spawn path that records base terms goes through it (compiler, both archetype factory paths, world entity spawner, generator).
- `base_range` parameter on `recalculate_combat_stats` and `get_effective_stats`; `apply.py` passes the body's.
- `FIELD_RULES` row for old checkpoints.
- Other writers of `combat.range`: the builder's `attack_range`, `apply.py`'s recompute, `survivor_rebuild._recomputed_combat` (unchanged: it builds from a body with no recorded reach). Views (`state_presenter`) read `range` only.
- Reach over 1 in archetype data: 9 of 30 (goblin_archer 3, apprentice_mage 3, forest_ranger 3, spirit_guardian 2, dragon_cult_champion 3, lizardfolk_shaman 3, arcane_mage 3, moon_cult_sorcerer 3, dwarven_hunter 3).
- No divergence entry: the Bible does not state a reach of 1 on recompute.
- PR body: "Design-fit: FIT (rpg-planner). Durable, one writer at spawn, survives, same shape as the four base values beside it, read by one function; no kind in it." Note: archers become more dangerous after their first wound. Watch: kills by goblin archers.

## Test Summary
Result: pytest not run (ruled out for this step), 3 existing tests expected to fail until the edits above are ruled.
Code health OK, import contracts 17 kept 0 broken, mypy gate 0 new, mechanism registry validate / atlas / capabilities / wiring OK. Kit: /mnt/data2/rpg-measure/goal-sweep/help_values/archer_reach_kit_v1.sh (not run).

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
- agent-working/tickets/inprogress/TCK-20261226-A-WOUNDED-ARCHER-LOSES-ITS-REACH.md
- agent-working/stored_artifacts/TCK-20261226-A-WOUNDED-ARCHER-LOSES-ITS-REACH/investigation.md
- agent-working/stored_artifacts/TCK-20261226-A-WOUNDED-ARCHER-LOSES-ITS-REACH/plan.md
- agent-working/stored_artifacts/TCK-20261226-A-WOUNDED-ARCHER-LOSES-ITS-REACH/test_plan.md

## Completion Summary
The body's own reach is now recorded at spawn and survives every derived-stat recompute. The new scene and unit tests are written but not run, and three existing shape pins await a ruling.
