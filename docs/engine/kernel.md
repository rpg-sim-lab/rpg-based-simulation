---
status: active
layer: engine
authority: P1
audience: developer
---

# Simulation Kernel Loop

The `Kernel` is the heartbeat of the RPG V2 Engine. It orchestrates the deterministic, tick-based execution of all simulation systems.

## The 7-Phase Kernel Loop

Every simulation "Tick" follows a strict 7-phase sequence to ensure determinism and prevent race conditions.

## The "Law of Ticks"

> [!IMPORTANT]
> **Deterministic Order**: Within the `Resolution` phase, entities are processed in a deterministic order (usually sorted by ID) to ensure that the outcome of a tick is identical given the same input state and seed.

| 1 | **Initialization** | Reset tick stats, collect hardware signals, and evaluate Governor policy. | Synchronous |
| 2 | **Scheduling** | Select which entities act this tick based on readiness and priority. | Synchronous |
| 3 | **Collection** | Workers execute "thought" processes and generate proposals. | **Concurrent** |
| 4 | **Resolution** | Collapse all proposals through the `AuthoritativeApplyPipeline`. | Synchronous |
| 5 | **Cleanup** | Finalize performance telemetry and hardware stats. | Synchronous |
| 6 | **Advancement** | Update world clock and commit the new state to the main container. | Synchronous |
| 7 | **Persistence** | Calculate state hashes and emit Replay trace events. | Synchronous |

---

## ⚠️ The "Sticky-Task" Law (decisions are made once; tasks persist)

> [!IMPORTANT]
> **A gate, filter, or policy placed at a decision point only sees the tick a decision is first
> made — not every tick the resulting task executes.** This is a structural property of the
> Scheduling phase, not specific to any one system, and it will silently defeat any check placed
> at the wrong point in the pipeline.

`_phase_scheduling()` (`src/engine/kernel.py`) calls `DeterministicScheduler.select_work()`
(`src/engine/scheduler.py`), which inspects `entity.task.work_kind`: if it is **already**
`ENTITY_ACT` or `ENTITY_MOVE`, the entity is re-scheduled as that same work kind again —
**without re-invoking the decision system** (`SimulationDomainLogic.execute_brain()` /
`TacticalDecisionSystem.evaluate_entity_intent()`). Only an entity with no active task (or one
whose task has just completed) goes through the decision path (`ENTITY_BRAIN` work kind) this
tick. `_phase_collection()`'s executor (`src/engine/executor.py`) then dispatches `ENTITY_ACT`
work straight to `SimulationDomainLogic.execute_action()`, bypassing `execute_brain()` entirely.

**Confirmed by direct measurement** (`TCK-20260915-COMBAT-ENGAGEMENT-POSTURE-NEVER-WIRED-TO-
EXECUTION`): in the reference metropolis scenario, 93.7% of real attacks had no same-tick call to
the decision function at all — they were repeat executions of a decision made on an earlier tick.
A gate placed inside the decision function itself measured **zero effect** on real outcomes for
this reason, even though the policy it implemented was correct.

**A sticky task needs a completion condition.** The law means a task that nothing ends is never re-decided. A pursuit
`ENTITY_MOVE` had none, so entities adjacent to a live target at full readiness never reached the decision pass
(`TCK-20261005-ENTITIES-ARRIVE-ADJACENT-TO-A-LIVE-TARGET-AND-STILL-NEVER-ATTACK`, 1953 of 1953 sampled). A pursuit now ends when its
live target is in attack reach (`docs/engine/contracts/tactical_contract.md` section 3). Any held move that names an entity
(`payload["target_id"]`), tracked or not, whatever its movement mode or reason, also ends when that entity is dead, inactive or
gone (divergence 2.273: a cover move held for hundreds of ticks on a dead threat). A held move that names no entity and has no arrival rule of its
own (`STALEMATE_BREAK`) ends within one tile of its `target_position` (divergence 2.274). Limit: a walk that never gets there is not
bounded by this rule; a `SEEK_COVER` move names a live threat and has no tracked kind, so it still stands on its cover point until a wake, an adjacent hostile, collapse or the threat's death (TCK-20261006-SEEK-COVER-LIVE-TRACKED-TOWARD-ITS-THREAT-LATENT-TRIGGER). Ending returns the entity to the idle task so the
brain decides at its next cadence. Any new task kind that persists across ticks must define how it ends. A held entity-tracking move is also woken for the brain every `redecide_cadence_ticks` while it is held (divergence 2.270), so a pursuit that never completes is still re-decided. A chase (pursuit, intercept, bracketing) that a step of the previous tick brought into attack reach of its living, perceived quarry, in line of sight, is brain work in that tick (divergence 2.362): the brain decides, and a finished move it gives no new task ends there. The completion condition of the dispatchers stays as the fallback. The same already holds for a finished leg of a flight.

**Events that wake a body with a running action** (`src.engine.action_wake`; on or off per event in `busy_wakes` of `interruption_settings.yaml`): a hit that took health; a threat engaged or closing, read every second tick; a danger report just made, or one that won its plan; a need that came to press during the action, on that tick and the next, never the one the action serves; its action ended or its target went, on the next tick. Nothing else wakes it, and it does not think at its usual turns. The long-term pass does not weigh such a body's plan at its cadence turn, only on two events, each asking its switch in `busy_wakes` (a new danger report: `cry`; a need come to press: `need`), and in the tick in which its action ends or is stopped, so the next choice is made under the plan of that tick. A hit or a threat goes to the brain alone, and a body at work does not start looking for a fight. When that pass changes the current project or step and the new step is not done by working where the body stands (another place, a creature, a rest), it asks the running action to stop, also one that started in that tick or a request that still waits for the last step's time; the action step of the next tick clears it, and the body decides on the tick after. No new plan, or a new one for this very place, leaves the work going on. The events below are for bodies with no running action. **Events that hand a held task back to the brain.** A held attack or skill that has resolved, hit or miss; the tick after a hit that took health (not a sleeper, nor a body already holding a strike on one of its attackers); the tick after the strategic pass started an engagement (not a sleeper, nor a held shift); a held walk the comparison chose (`CARRY_ON_DECIDED`), on its need-wake cadence turn; a held strike left with no task, where its subject is perceived and in reach, or stepped on the previous tick from a tile in reach, or the body itself stepped on the previous tick (not after the router refused a swing).

**A held move whose movement mode is replaced ends** (`TCK-20261216-A-HELD-MOVE-WHOSE-MOVEMENT-MODE-IS-OVERWRITTEN-IS-NEVER-RE-DECIDED-OR-ENDED`). The held task re-emits its own point, so a mode written over it by anything that
decides no task (an objective walk, the group `REGROUP`, a retreat pin, the craft-complete `WANDER` in `blacksmith.py`) left the new target overwritten and, the mode no longer naming a tracked kind,
the move neither woken nor completed. The apply path now ends such a move: an update that changes `movement_mode` on a body holding `ENTITY_MOVE`, and
carries no work kind or payload, also sets the idle task (`MovementCandidateSelector.end_overwritten_move`). The new target stands. Limit: a write in the mode the body already has does not
end the move and is still overwritten by the re-emission.

**An ending task must also stop the walk in the same tick.** The completion update clears the navigation target, but
`MovementPhase.route_movement_intent` (`src/engine/pipeline_phases/movement.py`) reads the tick-start target, so until
`TCK-20261006-HELD-ATTACK-TASK-AGAINST-AN-OUT-OF-RANGE-TARGET-IS-NEVER-RE-DECIDED` the pursuer still took one more step on
the completion tick: it stepped orthogonally adjacent, then sidestepped off adjacency, was struck for it under the rule of that time and waited a whole
extra brain cadence. The movement phase now skips an entity whose update carries `navigation.target_clear` with no new target.
A held `ATTACK` or `SKILL` that comes back `OUT_OF_RANGE` likewise ends (`docs/mechanics/02_combat_laws.md` section 7), since its non-empty payload
would never be re-decided.

**A dispatch that does nothing must say so.** A gate at the per-execution dispatch point (the action router's held-intent gate, once a combat-posture
gate) is correct, but if it returns a bare no-op the task is annotated `SUCCESS` and kept, and the scheduler re-dispatches it every
tick until the target dies (one entity held about 851 ticks). The router instead reports a typed failure
(`ReasonCode.ACTION_NOT_THE_HELD_INTENT`, `UNSUPPORTED_ACTION`) and `ActionRoutingPhase.route()` ends the task, so the brain
re-decides (`TCK-20261005-SILENT-NO-OP-RETURNS-IN-ACTIONROUTER-HOLD-THE-TASK-AND-ANNOTATE-FALSE-SUCCESS`,
`docs/guidelines/intentional_divergences.md` sections 2.69 and 2.296). A held intent that permits no attack, or does not name the
target, refuses the swing; no held intent refuses nothing.

**Implication for anyone gating a decision-then-task mechanism** (combat, movement, any future
system with the same shape): a check placed at the decision point only governs the tick a fresh
decision happens. To actually govern every tick a task executes — including sticky repeats — the
check must live at the real per-execution dispatch point (e.g. the domain action router,
`src/engine/domain/action_router.py`'s `execute_action()`), not at the decision point. Measure
whether the gate's own instrumentation fires on the same tick as the outcome it's meant to gate
before trusting a "no effect" result — a decision-point gate showing zero effect is exactly what
this law predicts, not evidence the gate's policy is wrong.

---

## 🛡️ The "Stability Guard" Law

The Kernel enforces a two-tier isolation model for read-only phases (Scheduling, Collection):

**Tier 1 — Gross Isolation Guard (all run modes)**
`_guard_gross_isolation()` runs unconditionally in standard (non-audit) mode after each read-only phase. It checks `len(state.entities)` and `state.tick` — two O(1) integer reads with negligible overhead. Detects entity creation/deletion mid-phase and tick advancement outside the authoritative pipeline. Field-level mutations within existing entities are **not** detected.

**Tier 2 — Full Stability Guard (audit_mode=True only)**
`_guard_stability()` is active only when `Kernel` is initialized with `audit_mode=True` (used in certification scenarios). It:
- **Fingerprints**: At the start of the tick, an MD5 fingerprint (`AuthoritativeState.fingerprint()`, `StateFingerprinter`, `src/replay/fingerprint.py`) over selected gameplay state domains (not every field; see `known_limitations.md` §2.3 and §2.4) is captured.
- **Verifies**: After non-mutating phases (Scheduling, Collection), the fingerprint is re-verified.
- **Halt Law**: If the hash changes during a read-only phase, the Kernel triggers an **Immediate Halt** to prevent state corruption and identify "leakage" in system logic.

**Detection coverage summary:** See `docs/engine/known_limitations.md` §2.3 for the full violation-type matrix. Isolation breaches that change only entity field values (not count or tick) are invisible in standard runs — `audit_mode=True` is required for complete enforcement.

## 🛡️ The "Hard Law Compliance Guard" Law
During the **Advancement** phase, before the state is committed and persisted:
- **Active Validation**: The Kernel invokes the `HardLawMonitor` on the tick's `dirty_set` and refined state.
- **Mode-Specific Policies**:
  - **`LIGHT`**: Increments cumulative counts and logs structured warnings without aborting tick progression.
  - **`DEBUG` / `CERTIFICATION`**: Immediately throws `HardLawViolationError` and halts loop execution, preventing the corrupt state from being persisted or exposed to APIs.

## ⚡ Concurrency & The Resolution Bottleneck

- **Concurrent Collection**: the Deliberation phase is the only window for parallel execution. Workers analyze the world state in parallel using **Immutable Snapshots**.
- **The Singular Bottleneck**: the Resolution phase is the definitive point of truth. All proposals are sorted (by Class Priority, then Local Priority, then ID) to ensure bit-identical resolution regardless of worker execution order.

See also: [`docs/architecture/kernel_concurrency_design_philosophy.md`](../architecture/kernel_concurrency_design_philosophy.md)
for the full design-philosophy narrative behind this section — why Collection is fork-join instead
of asyncio/anyio, how race-safety is structurally enforced, and how the RuntimeMode ladder degrades
gracefully under load.

---

## 📈 Observability & Telemetry
The Kernel maintains a `TickAudit` record for every cycle, capturing:
- **Phase Costs**: Millisecond duration of each phase for bottleneck analysis. Each millisecond is counted once: `resolution_overhead` is the resolution wall time minus every sub-phase cost the refinement pipeline recorded, so `sum(phase_costs)` is the tick's cost, which becomes the governor's `tick_compute_ms` (DEV-017, INFRA-425).
- **Signal source**: The pressure signals the governor receives are built by `src/engine/signal_source.py`, chosen by `select_signal_source(profile, audit_mode)`: `audit_mode` zeroes them; otherwise the profile's `signal_contract` picks the Live (measured) or Canonical (modelled) source. The run manifest records the contract and the work-model version (DEV-018, INFRA-426, INFRA-427).
- **Run conditions**: the run manifest also carries a typed `run_conditions` record (`RunConditions`): the governor and executor class names the kernel actually holds, `max_tick_budget_ms`, `audit_mode`, `no_frame_pacing` and `worker_manager` (the class behind a non-sequential executor, `None` when the executor is sequential, so a threads run and a remote run differ). The kernel writes it once, with one `update_manifest` call after the executor is chosen. It is run setup only: it is not in hashed state or the event stream, and a manifest without it (an older run, or one that stopped before the executor was chosen) still loads. `tools/test_architecture/pinned_runner.py` derives PINNED or NOT_PINNED from this record alone and is the one definition of the pinned runner (INFRA-440); a run on any executor other than `LocalSequentialExecutor` is NOT_PINNED, and the gate candidate, the paired arms and `rpg_measure` refuse it.
- **Rejection Delta**: Count of proposals rejected by the refinement pipeline.
- **Compute Ratio**: Current tick duration vs. the allowed `max_tick_budget_ms`.

### Budget Overrun (report-only)
If a tick exceeds the profile's `max_tick_budget_ms` mid-resolution, or its end-of-tick compute exceeds
the smaller of that cap and twice the recent average (after tick 5), and `audit_mode` is off, the Kernel
calls `Kernel._report_budget_overrun` (`src/engine/kernel.py`). It:
1. Records `RuntimeStatus.budget_overrun_ms`, `budget_overrun_tick` and `total_budget_overruns`.
2. Raises the watchdog alert with the phase-by-phase cost breakdown and logs a "exceeded budget" warning.

It never drops a result and never forces `DEGRADED`: every result is processed, so what a run computes
does not depend on host speed. The governor's own `tick_compute_ms` input can still move the mode (PERF-D1
input 1). Before DEV-014 (`TCK-20261006-PERF-TICK-BUDGET-THROTTLE-REPORT-ONLY`) an overrun dropped the
remaining resolution queue and forced `DEGRADED`; see `docs/engine/deterministic_execution.md`.

---

## 🔒 Content Hot-Path Guard (WORLD-CAT-004)

`CatalogRepository.load_all()` is forbidden during a kernel tick. The Kernel sets a thread-local flag `_tick_context_active.active = True` inside `tick_once()` and clears it in a `finally` block. If `load_all()` is called while the flag is set, `ContentHotPathViolation(RuntimeError)` is raised immediately.

**Warmup**: `Kernel.__init__()` calls `ContentWarmupService.warmup()` first, to load all content singletons before the first tick. This guarantees the hot-path guard never fires under normal operation.

**A refused catalog stops the kernel** (TCK-20261223-A-CATALOG-REFUSED-AT-WARMUP-STOPS-THE-KERNEL-INSTEAD-OF-A-WARNING): the shipped content is loaded strictly, so a file of any registered family that cannot be read, a record its schema rejects, a duplicate id, a missing required file, or a settings value its load check refuses raises from `Kernel.__init__()`, before a worker or a file is opened. The error names the file when a file is missing or unreadable or its schema rejects a record; other refusals name the family, the record or the id. No behaviour consumer then holds the refused catalog. Limits:
- An optional settings file that is missing or empty, or whose record has another id, is not refused here: its reader refuses when the value is read, which can be inside a tick.
- The item, recipe, resource and service registries are filled once, when the registries are imported, from their own load, and are not compared with the catalog loaded here. If the content or the working folder changes between that import and the kernel, the two can differ.
- `social/personality_bias.yaml` is not a registered family, so it is not checked here.

---

## 📊 Resource Snapshot and Lifecycle Supervisor

### `Kernel.resource_snapshot() -> list[SubsystemPressureReport]`
Collects advisory `pressure_report()` from all owned subsystems (event recorder, replay). Errors per subsystem are swallowed — this is a read-only diagnostic method, never called on the tick hot path.

### `Kernel.shutdown() → ShutdownResult` + `Kernel.shutdown_report() → ShutdownReport`
`shutdown()` return type is unchanged (`ShutdownResult`, `src/core/lifecycle.py`), which carries:
- `final_tick` / `final_hash` — the run's last tick and its final canonical SHA-256
- `replay_outcome` / `overall_outcome` — `LifecycleOutcome` (`SUCCESS`/`TIMEOUT`/`SKIPPED`/`FAILED`)
- `failure_reason` — optional failure detail string
- `verification_level` — `"FULL"` or `"REDUCED"`; see "State Hashing in Phase 7" below and
  `docs/engine/known_limitations.md §2.4`

After shutdown, `shutdown_report()` returns a cached `ShutdownReport` with:
- `workers_started` / `workers_stopped` — lifecycle accounting
- `pending_replay_flushes` — from `ReplayManager.replay_metrics()`
- `survival_event_counts` — from `EventRecorder._survival_event_counts`
- `open_file_handles` — from `psutil` (or -1 if unavailable)
- `outcome` — `"SUCCESS"` / `"PARTIAL"` / `"FAILED"`
- `warnings` — list of advisory strings

`BehaviorWorker` threads (named `"behavior-normalization-worker"`) are joined with a 1-second timeout during shutdown. Non-stop generates `outcome = "PARTIAL"` and a warning entry.

**Run observers.** The kernel does not import the quality layer. It takes `run_observers`, a
sequence of factories (`src/engine/run_observer.py`). When observability is not OFF it builds them
in `Kernel.__init__`, hands each observer's `on_envelope` to the `EventRecorder`, and calls each
observer's `close` at each `Kernel.shutdown()` (a repeated call must be harmless). A failing `close` is logged and the next one still runs. A normal run
passes `STANDARD_RUN_OBSERVERS` (`src/observability/standard_run_observers.py`), which holds the
SimQ observer; a kernel given none scores nothing.

**Shutdown ordering (EventRecorder before the observers close)**: `Kernel.shutdown()` calls
`_event_recorder.shutdown()` first, which stops its `QueueDrainWorker` thread and drains what is
left through the file, the stream and every envelope function, and only then closes the observers.
The SimQ observer's close writes the quality report and shuts down `QualityPersistence`. The order
is not a hard guarantee: the worker is joined with a 1-second timeout, so an envelope function still
running after that can be called after `close`. An observer must not raise then;
`QualityPersistence.write()` logs a warning for a write after its file handle closed. See
`TCK-20260830-KERNEL-SHUTDOWN-PERSISTENCE-DRAIN-ORDERING-HAZARD` and
`docs/parity_ledger/infrastructure.yaml`'s `INFRA-249`.

---

## State Hashing in Phase 7 (Persistence)

Phase 7 emits a `TICK_END` replay event whose `hash` field is either a SHA-256 canonical
hash or `null` (with a `digest_status`). Which one is the replay hash cadence (PERF-D5 amendment
2026-11-29), decided by `CanonicalHashScheduler.replay_digest` from the active `GovernorPolicy`,
`audit_mode`, the tick number and the profile switch `replay_digest_every_tick` (default off):

```
switch off, audit_mode  →  hash at every multiple of 100;       other ticks null (not_computed_cadence)
switch off, live        →  NORMAL / CONSTRAINED: null (not_computed_cadence)
                           DEGRADED:             null (not_computed_live_policy)
switch on               →  audit_mode, or richness "FULL": hash every tick
                           live DEGRADED:        null (not_computed_live_policy)
SURVIVAL, or replay off →  no TICK_END event
```

Before the first tick's phases, and outside every phase timer, an `audit_mode` run with replay allowed
whose state is at tick 0 emits one `RUN_START` replay event with the tick-0 hash.

The **canonical hash** (`CanonicalStateHasher.get_hash()`) is a full SHA-256 over all
authoritative state fields — entities, regions, resources, buildings, groups, RNG
checkpoint, and more. It is the complete determinism proof. Phase 7 computes it only at the ticks above.

The **lightweight fingerprint** (`StateFingerprinter.get_fingerprint()`) is an MD5 over
the most gameplay-visible state (entities, strategic state, resources, regions, groups).
It is emitted in `REFINED_UPDATE` events in all replay-enabled modes (NORMAL, CONSTRAINED,
DEGRADED). It is NOT a complete determinism proof — buildings, corpses, ground items,
chests, home storage, camps, tile indices, and the RNG checkpoint are excluded.

**Shutdown always emits the final canonical hash** regardless of runtime mode.

See `docs/engine/known_limitations.md §2.4` for the mode-by-mode table and the full list
of fingerprint domain gaps. See `docs/engine/deterministic_execution.md` for the
determinism contract and divergence detection tools.

These per-tick gates stay deliberately conditional — they are never made unconditionally
always-on. Instead, `Kernel.shutdown()` derives a run-level `verification_level`
(`"FULL"` / `"REDUCED"`) from `RuntimeStatus.max_mode_reached`, the worst `RuntimeMode`
reached at any point in the run, and surfaces it on `ShutdownResult.verification_level`,
`RunManifest.verification_level`, and `run_report.json`/`.md`'s
`metadata.verification_level`. See `docs/engine/known_limitations.md §2.4` (subsection
"Run-level `verification_level` label") for the full derivation and rationale.
(TCK-20260817-DETERMINISM-VERIFICATION-GAP-EPIC, INFRA-363.)

## Phase Domain Permissions

Each phase declares allowed read, write, and emit state domains. Declarations are in `src/engine/phase_domain_permissions.py` and enforced by `tests/architecture/test_phase_domain_permissions.py` (RPG-INFRA-155/156/157).

| Phase | Read domains | Write domains | Emit domains |
|---|---|---|---|
| INIT | policy, platform, infra | policy, infra | — |
| SCHEDULING | entity, policy | schedule | — |
| COLLECTION | entity, schedule | proposals | — |
| RESOLUTION | proposals, policy, entity | entity, world, policy, infra | events, replay |
| CLEANUP | platform, infra | infra | — |
| ADVANCEMENT | entity, lifecycle | lifecycle | events |
| PERSISTENCE _(non-authoritative)_ | entity, world, events | replay | replay, events |

**Key invariant:** RESOLUTION is the sole phase that declares `entity` and `world` write access. All other phases are structurally prohibited from directly writing authoritative entity/world state.

**RNG consumption matches this table:** `docs/engine/contracts/simulation_kernel_contract.md` §7.1 traces the actual `DeterministicRNG` consumers (`EntityGenerator`, `QuestGenerator`, `GuildAction`) and confirms all of them run inside `Kernel._phase_resolution()`, never `_phase_collection()` — consistent with COLLECTION's `proposals`-only write domain above. The Collection-phase worker path itself consumes no RNG.
