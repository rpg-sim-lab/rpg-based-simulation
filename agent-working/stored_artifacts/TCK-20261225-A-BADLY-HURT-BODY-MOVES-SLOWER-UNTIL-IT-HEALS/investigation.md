---
status: active
layer: engine
authority: P1
audience: agent
ticket_id: TCK-20261225-A-BADLY-HURT-BODY-MOVES-SLOWER-UNTIL-IT-HEALS
artifact_type: investigation
tags: []
date: 2026-12-25
phase: open
---

# Investigation: a badly hurt body moves slower

Read on main at 62c5c1511. Line numbers are re-read when code starts (after scored brain PR 2).

## Status effects today

- `StatusEffectState(kind, source, magnitude, expires_tick)` in `core/state.py`, held as `CombatComponent.status_effects`, already in the canonical form (`[]`).
- No src writer of the record or of `StatusEffectUpdate`; tests and one test helper only. `StatusEffectPatch` removes by kind, then appends, no de-duplication.
- No expiry phase; nothing reads `expires_tick`; death clears nothing.
- Readers, all by kind: `legality.py` (frozen, stunned), `actor_validity.py`, `combat.py`, `intelligence.py`, `work_queue.py`.
- No presenter shows effects; no event reports them. `StateFingerprinter` (replay) does not include them.
- `tests/helpers/act_proposal_scenes.py` notes that the read-only view empties effects held as a list, so the rule writes a tuple. The view's code path for that was not traced: test it.

## Health writers

- `CombatPatch.apply` (with `settle_health`).
- `apply.py`: the passive step (starving drain, natural heal); the derived-stat recompute (`max_hp`) and the level refill.
- Both routes pass `ApplyPath._compute_entity_changes`: passive step first, then the entity update, then region upkeep.
- Outside it: world compile and the builders (bodies born at chosen or full health), campaign survivor rebuild (full), checkpoint load, `killed_this_tick` (a judgement copy).
- A mid-tick `ApplyPath._apply_entity_update` runs only the update half, so it does not settle.

## Step time

- `MovementSystem._step_ready_tick` is the only writer of step time: ordinary step, yield, both halves of a swap. It never gives more than one step a tick; road cost is 0.5.
- `rpg_depth.TerrainCostService.get_path_cost` sums tile costs for a path and knows no body. Its callers were not traced.
- Which body object (start of tick or mid-tick) reaches `_step_ready_tick` was not traced; the plan's limit "a blow slows the next step" rests on settling happening at apply.

## Events

- Push shapers see prior state and update only; an applicator-made change has no update record.
- The extractor's per-entity pass visits only ids in `update.entity_updates`; `extraction/bodies.body_events` reads every body.

## Overlap

- Scored brain PR 2 (at 94f3409cb) changes neither `movement.py` nor the step-time sites. The region-edge fix touches no movement file. The reroute rung has no open branch.
