---
status: active
layer: engine
authority: P1
audience: developer
---

# Substrate Baseline Contract

## 1. Purpose
This document defines the authoritative law for the deterministic single-process engine substrate. It establishes the stable foundation required for RPG gameplay attachment.

## 2. Scope
The scope is limited to the **deterministic single-process runtime path**. 
- **In-Scope**: Kernel phase execution, apply-path closure, deterministic work-order closure, canonical checkpoint proof, authoritative vs non-authoritative mutation boundaries.
- **Out-of-Scope**: Replay hardening, real signal hardening, governor behavior expansion, worker deepening, certification broadening, RPG gameplay attachment.

## 3. Deterministic Single-Process Baseline
The local single-process path is the absolute source of truth for:
- Tick semantics (incremental progression).
- Authoritative apply semantics (mutation purity).
- Work ordering (deterministic selection).
- Checkpoint identity (state integrity).
- Reference behavior for concurrent equivalence testing.

## 4. Kernel Orchestration Law
The `Kernel` MUST execute the following 6 phases in strict sequential order. Each phase has one owner and a defined boundary.

1. **INIT**: `Kernel` - Context setup, Governance, policy evaluation.
2. **SCHEDULING**: `DeterministicScheduler` - Work selection under current policy.
3. **COLLECTION**: `WorkerManager` - Work packetization and execution (Local/Concurrent).
4. **RESOLUTION**: `ApplyPath` - Authoritative deltas application and state generation increment (+1).
5. **CLEANUP**: `Kernel` - Internal metrics and state finalization.
6. **ADVANCEMENT**: `RuntimeStatus` - Signal recording and tick seal.

### Observational Boundary
The **PERSISTENCE** hook and all other hooks (Replay, logging, metrics) are **non-authoritative**. They must NOT modify `AuthoritativeState` and should execute after the tick is logically sealed at the **ADVANCEMENT** phase.

*Cross-reference: this 6-phase authoritative count plus the PERSISTENCE hook together form the 7 phases named in [`docs/engine/kernel.md`](../kernel.md) and [`docs/engine/architecture.md`](../architecture.md) — the two framings are equivalent, not contradictory: this section enumerates only the authoritative-mutation-eligible subset (`get_authoritative_phases()`), while the other docs enumerate all 7 phases the `Kernel` executes per tick.*

## 5. Authoritative Apply Law
- **Singular Mutation**: `ApplyPath.apply_generation` is the ONLY entry point for updating `AuthoritativeState`.
- **Generation-Based**: State transitions produce a new immutable instance (`replace`).
- **No Hidden Aliasing**: Nested structures (entities, properties) must be copied or treated as immutable to prevent side-channel mutation.
- **Sorted Inputs**: All collections (entities, resources) MUST be sorted by key before application to ensure order-invariant deltas.

## 6. Deterministic Work-Order Law
The `DeterministicScheduler` MUST select and order work items according to these fixed rules:
1. **Class Hierarchy**:
   - `CRITICAL` (Entity Actions) first.
   - `PERIODIC` (Subsystem Upkeep) second.
   - `DEFERRED` (Debt Draining) third.
   - `OPPORTUNISTIC` (Optional Enrichment) - Gated/Disabled in the current baseline.
2. **Tie-Break Rules**:
   - **Critical**: Sorted by `(-readiness, owner_id)`.
   - **Periodic**: Sorted by `(due_tick, owner_id)`.
   - **Deferred**: Sorted by `owner_id`.
3. **Invariance**: Work selection must depend only on the current `AuthoritativeState` and `GovernorPolicy`, not on previous tick transients or wall-clock time.

## 7. Canonical Checkpoint Law
The `CanonicalStateHasher` defines the proof of integrity.
- **Authoritative Only**: Only fields in `AuthoritativeState` are included. Governance, replay, and status fields are strictly EXCLUDED.
- **Canonical Structure**:
  - `tick`, `seed`, `world_time`: Exact values.
  - `entities`: Sorted by integer ID.
  - `global_resources`: Sorted by string key.
  - `rng_checkpoint`: Exact state.
- **Serialization**: Compact JSON (sorted keys, no whitespace) hashed via SHA-256. The scheme is `flat-sha256-v14`: v14 (`TCK-20261229-EATING-GEAR-AND-POTIONS-TAKE-TIME`) is v13 without `last_meal_tick` in a body's needs, nothing else changed. v13 (`TCK-20270102-WOUNDS-HEAL-IN-KINDS`) is v12 with `healed_ticks` in place of `healed` and `scar_created` in a wound and with `max_hp_penalty` in a scar, nothing else changed. v12 (`TCK-20261213-REST-PRESSURE-ONLY-FALLS-AND-HAS-NO-FLOOR`) is v11 without `rest_pressure` in a body's needs, nothing else changed. v11 (`TCK-20270102-A-QUESTION-NOBODY-CAN-ANSWER-FILLS-A-BODYS-PLACES`) is v10 without `seeking_project_id` in an open question, nothing else changed. v10 (`TCK-20261215-THE-PURSUIT-STALEMATE-COUNTER-COUNTS-DECISIONS-NOT-LOST-GROUND`) is v9 plus `nearest` and `no_gain` in `task.approach` and without `stale_ticks` in a pursuit's task payload, nothing else changed. v9 (`TCK-20261228-BIRTH-TALENT-AND-POINTS-A-LEVEL-PER-KIND`) is v8 with `genetic_profile` renamed to `birth_gift` and `father_genetic_profile` to `father_gift`, nothing else changed. v8 (`TCK-20261229-ONE-RECORD-OF-WHAT-A-BODY-IS-DOING`) is v7 without the entity's `interaction` key and with `action` always present (null when the body is idle), nothing else changed. v7 (`TCK-20261228-ONE-CARD-PER-CREATURE-HOLDS-TRUST-GRUDGE-AND-DEFEATS`) is v6 with the seven per-creature social keys replaced by one `cards` key, nothing else changed. v6 (`TCK-20261224-COGNITION-CUTS-THAT-MOVE-THE-STATE-HASH-LAND-IN-ONE-PR`) is v5 without the keys of the dormant cognition and social fields, nothing else changed. v5 (`TCK-20261103-A-GROUP-HIT-RECORDS-ONLY-ITS-FIRST-ATTACKER`) is v4 plus `CombatComponent.last_hit_attackers` and `last_hit_damages`. v4 (`TCK-20261109-A-FLIGHT-WEIGHS-THE-FREE-SWING-IT-WOULD-TAKE`) is v3 plus `CombatComponent.last_hit_damage`, nothing else changed. Before it, v3 (`TCK-20261024-PROOF-DIGEST-HASHES-THE-CARRIED-STATE-IT-OMITS`) is v2 plus the seven carried-state fields v2 omitted: `item_instances`, `recent_world_events` (hashed as the ordered window), `quest_registry`, `factions`, `clans`, `information_providers` and `CombatComponent.last_hit_tick`; nothing else changed. Before it, `flat-sha256-v2` was v1 minus the two keys `periodic_due_ticks` and `work_debt`, which were removed from the state with work debt (`TCK-20261004-WORK-DEBT-RETIRE-STEP2-CODE`); digests of different schemes are never compared.

## 8. Forbidden Placeholder Behavior
- **No Scheduler Placeholders**: Opportunistic work branches must be explicitly gated or removed if not implemented.
- **No Baseline stubs**: The single-process tick path must not contain `pass` stubs or TODOs that affect ordering or mutation.
- **No Placeholder Tests**: Baseline runtime law tests must have real assertions, not just successful execution of a skeleton.

## 9. Non-Goals
- Real signal truth
- Replay lifecycle safety
- Concurrent equivalence
- Full certification

## 10. Verification Status
This contract is **FROZEN** for the Gameplay Attachment baseline and verified by the following:
- **Test Matrix**: `docs/archive/engine_matrices/ma_test_matrix.md`
- **Closure Guard**: `tests/integration/kernel/test_milestone_a_closure.py`
- **Integrity Guard**: `tests/integration/kernel/test_substrate_freeze_contract.py`

## 11. Divergence Policy
Any intentional divergence from this baseline must be logged in `docs/guidelines/intentional_divergences.md`.
