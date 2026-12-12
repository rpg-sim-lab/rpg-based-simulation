---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261209-EVERY-ACTION-THAT-BYPASSES-GOAL-SCORING-IS-LISTED-AND-TRACED
phase: done
date: 2026-12-09
tags: [cognition]
---

# Investigation v2 (v1 + sections 7-8; held in drafts/ until the worktree exists)

Facts come from `reflex_paths_v2.md` (sha256 bf53b238591cf225c889d2108245d7611ae695b17bbd1b3b979b0dde8ac9b190), read from origin/main dbc85699c. All inspected; nothing was run. This file is written before implementation (not a close-time artifact).

## 1. What bypasses goal scoring

`TacticalDecisionSystem.evaluate_entity_intent` (src/engine/tactical.py:211) is the one decision pass that runs for a body that gets the brain (`execute_brain`, engine/domain/cognition.py:32). Its fixed order: legality guard, collapse, goal hysteresis, panic flee, leash return, safety-pressure retreat, avoid, in-place survival (rest / eat carried / eat at corpse), the pressing-need path, the no-hostile branch (objective step, guard obligation, regroup), then target selection and the combat ladder (stalemate break, notice-unengaged-hostile, cover, low-HP retreat, bracketing, guarding, intercept, chokepoint hold, kiting, attack/skill, held swing, pursuit). 24 rows (R00-R24) plus 11 writers outside it (X01-X11) are in the table; the full table is the ticket's stored inventory.

Owner's case (flee although very hungry): R03/R05/R06 sit before R07/R08, so a present threat beats hunger at any hunger level (R05 does not read `need_first`). That fixed order is input to the cognition rework, no change here.

## 2. Constants

Gate thresholds are code constants (examples: panic 0.4, cautious 0.75, rest min sleep debt 20.0, eat-carried hunger 40.0, retreat step 10.0, stalemate 10). Data today: `closing_recent_ticks` 10 and `engagement_hold_ticks` 21 (data/content/strategy/engagement_settings.yaml), the need and drive profile levels (safety, rates). The rework moves them; this ticket lists them.

## 3. What the trace records today (none of the reflexes)

- `goal_choice_trace` (src/observability/cognition/goal_choice_trace*.py): one record per tier-5 goal competition, written from `StrategicIntelligenceSystem.evaluate_strategic_intent` through the run-scoped slot `src/core/active_goal_choice_trace.py`. Flag `OBS_GOAL_CHOICE_TRACE`, off in every mode. Kernel builds and closes the writer (`start_goal_choice_trace` / `stop_goal_choice_trace`, decision_trace_writer.py:196-221, kernel.py:287, 1180).
- `decision_trace_writer`: scored adventure routes only.
- `event_shapers.py:157`: LEASH_RETURN and STALEMATE_BREAK become a `combat_engagement_ended` event (2 reasons of ~25), not a decision-trace record.
- The task payload `reason` survives on the entity as the LAST reason only, with no gate inputs.

## 4. Precedent for the neutrality test

tests/integration/observability/test_goal_choice_trace_kernel.py runs the same seed with the trace on and off and compares `CanonicalStateHasher.get_hash` every tick (test at l.135). tests/architecture/test_goal_choice_trace_guards.py pins that the hook reaches no file I/O, no clock, no random source, and that the slot module imports nothing from observability. The reflex trace should keep both properties.

## 5. Risks found

1. **Layering.** `src/engine` must not import `src.observability` (intelligence.py imports only the core slot). The reflex hook must go through a core slot like `active_goal_choice_trace`.
2. **Code health.** `evaluate_entity_intent` is ~600 lines with ~25 return sites; wrapping each return adds lines and branches to a function that is already large. complexipy rows that are new block; jscpd is report-only.
3. **Process pool.** `worker_manager.py:93` can use a `ProcessPoolExecutor`; a writer slot set in the main process is empty in a child, so a process-pool run would silently lose reflex records. The goal-choice trace does not have this problem (the competition runs in the main strategic pass). To be documented as a limit and checked in the plan's first step (which executor the gate worlds use).
4. **Volume.** One record per brain decision, not per goal competition: far more lines than the goal-choice trace. The bounded queue counts drops; the summary reports them.
5. **Reason strings are not identifiers.** `payload["reason"]` shares PANIC_RETREAT between R03 and R15 and has no value for collapse, hysteresis, objective steps, attack, pursuit. A typed id needs its own enum.
6. **Dead paths found on the way** (go to the dormant-flags ticket, not this one): D1-D3 in the inventory (redirection system unwired, progression conversion behind an OFF flag, `ActionIntentAdapter._traces` with no src reader).

## 6. Not decided here

Whether the PositioningService scans (cover radius 5, 121 tiles each with a line-of-sight test) are worth a performance note: out of scope (owner: no engine optimisation now).

## 7. Which executor the gate worlds use (code read, not a run; added in v2, ruling (b))

- `Kernel.__init__` builds `WorkerManager(max_workers=profile.max_worker_count, max_queue_depth=profile.max_queue_depth)` (kernel.py:142-145) and never passes `use_processes`, whose default is False (worker_manager.py:70): production kernels use a THREAD pool (worker_manager.py:94-95), never a `ProcessPoolExecutor` (only reachable by a direct `WorkerManager(use_processes=True)`; no src caller found).
- Executor choice (kernel.py:196-201): an injected executor, else `ConcurrentExecutionAdapter` when `profile.max_worker_count > 0`, else `LocalSequentialExecutor`. The certification harness forces `max_worker_count = 0` (certification/harness.py:297); `domains/campaigns/runner.py:87` uses 1; `config/loader.py:35` default profile 4; `config/profiles.py` presets 2/4/8/16; the CLI passes `args.workers` (cli/entry.py:196, 278). I did not open the rpg gate's own run profile; it is the one fact to confirm in step 1 of the implementation (read `tools/rpg_measure` / `tests/simulation_quality/rpg_gate` profile arguments, no run).
- Consequences for the trace: (1) the module-level slot is visible to pool threads (threads share the module), so reflex records are written from a thread-pool run: the process-pool risk in section 5.3 is NOT a limit for the kernel path (kept only as a note for a direct process-pool manager). (2) With `max_worker_count > 0`, ENTITY_BRAIN items run on worker threads (`worker_logic.default_simulation_worker` -> `execute_brain(packet, packet.subject)`), so the order in which records enter the queue is not the sequential entity order: the file order of a threaded run can differ between runs. Hash neutrality is unaffected (records are not state); the determinism test (two seeded runs give identical lines) runs with `max_worker_count = 0` or compares lines sorted by `(tick, entity_id, reflex)`, and the contract says the file order is not guaranteed under a worker pool. (3) In the worker path `evaluate_entity_intent` receives the `WorkerPacket` as `state` (worker_logic.py:48 passes `packet`): `note_reflex` must read only `state.tick` (present on the packet; tactical.py already reads `state.tick`) and the values passed in, never the full state API.

## 8. mechanisms.yaml entries I would touch (sent to rpg-planner; I do not edit the file)

All in `registries/mechanisms.yaml`, mechanism `tactical_decision` (l.200-): (1) `implemented_by` gains the reflex sources that set an action outside scoring and are not listed yet: `src/engine/tactical_rest.py::in_place_survival_update`, `src/engine/tactical_avoid.py::avoid_what_can_eat_me`, `src/engine/tactical_hold.py::leash_return_update`, `src/engine/sleep_debt.py::collapse_update`, `src/engine/building_arrival.py::building_arrival_update`; (2) `implemented_by` gains the new trace pieces: `src/engine/tactical_reflex.py::note_reflex`, `src/core/reflex_id.py::ReflexId`, `src/observability/cognition/reflex_trace.py::build_reflex_record`; (3) the `summary` could gain one sentence: "Before the goal path it runs a fixed order of reflexes with code constants (collapse, panic flee, leash, safety retreat, avoid, rest/eat in place), traced by OBS_REFLEX_TRACE; see the reflex paths inventory (TCK-20261209-EVERY-ACTION-THAT-BYPASSES-GOAL-SCORING-IS-LISTED-AND-TRACED)". Editing these cited modules without the entry changing will make `mechanism_registry_changed_code_check.py` print its advisory; adding (1)-(2) answers it. A `verified:` re-stamp is rpg-planner's call. Any note edit makes `docs/brainstorm/mechanism_verification_view.md` stale (R0 regenerate list).
