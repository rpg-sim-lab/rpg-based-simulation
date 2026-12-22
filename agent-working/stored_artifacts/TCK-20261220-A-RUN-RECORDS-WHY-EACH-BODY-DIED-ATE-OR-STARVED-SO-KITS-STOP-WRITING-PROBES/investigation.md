---
status: active
layer: observability
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261220-A-RUN-RECORDS-WHY-EACH-BODY-DIED-ATE-OR-STARVED-SO-KITS-STOP-WRITING-PROBES
date: 2026-12-20
tags: [observability]
---

# Investigation: what an observer can see of deaths, meals, refusals and food in reach

Evidence label for everything below: **inspected** on origin/main aaf658515 (read, not run). Cost figures are inference and say so.

## 1. Two facts that shape the plan

**F1. Kits run with recording OFF, and OFF observes nothing.** The rpg_measure launchers set `SIM_OBS_MODE=OFF` (`person_attack_run.py:31`, `subject_trace_run.py:38` and the three own-job launchers), and the spies refuse any other mode. `Kernel._phase_observability` returns at once when the mode is OFF (`src/engine/kernel.py:954-958`), so the event extractor, `RunLedger`, `DeathLedger` and `SleepLedger` never run there. Extending the extractor alone, as the ticket's Approach suggests, would leave every kit without a record. The record needs its own switch, independent of the mode, and one call before that return.

**F2. A full loot refusal never becomes `INTERACTION_RESET`.** This corrects point (a) of ruling 7887024436.
- `InteractionPhase._target_at` (`pipeline_phases/interactions.py:15-36`) asks `lootable_corpse`. When the body would be left with nothing it returns None, so no interaction is proposed: no update, no reset, no counter.
- If a channel is already open, `InteractionSystem.enforce` sets `reset=True` and continues without touching `rejections_delta` (`interaction.py`, the `proposed_items is None` branch). `INTERACTION_RESET` counts movement, target-switch and damage interrupts only.
- A partial refusal (coin or other goods beside refused meat) is an **accepted** CORPSE transfer that leaves the meat on the body (`conservation._corpse_result`).

So a hook on `INTERACTION_RESET` would miss the refusals q128 counted (it wrapped `corpse_take`). The derived route still works with no hook in a listed file: ask the pure `corpse_take(body, prior state, corpse)` whenever a body's target tile holds a corpse, which is the question the router asks.

## 2. What exists and what is missing

| need | exists | gap |
|---|---|---|
| death cause, last attacker, hazard | `LifecycleComponent.death_record` (`core/death_cause.py`) | attacker's kind and culture; OFF mode; removals (`entities_remove`), which have no record |
| meal | `is_meal` (`starvation_watch.py`), `meal_eaten` with `sources` | what was eaten; OFF mode |
| what left a stack or a body | `RunLedger._items_that_left` | private to the ledger |
| attack rows | `RunLedger._count_attacks` (group and person keys) | eids |
| lines | `WEAKENED_LINE` 85, `STARVING_LINE` 95 (`core/need_lines.py`); escalation onset passed to `reset_run_state` as `escalated_hunger` | downward crossings |
| food a body knows of | `known_place_of` (usability filter, public), `ways_in_reach` (`src/ai/goals/ways.py`) | a list, not only the nearest |
| refusal verdicts | `refuses_body_kind`, `corpse_take`, `corpse_meal` (pure) | nobody records them |

- A failed EAT ends its task with `payload_set={}` (`pipeline_phases/actions.py`, `_ENDS_HELD_EAT_REASONS`), and its rejection event carries no target, so the corpse id reaches no observer. The body's hunger objective in the prior state names the corpse (`tactical_avoid.eat_at_hunger_corpse`). The in-place route already filters refused, empty and far corpses.
- `update.rejection_events` holds each refusal with its action or transfer kind and `KIND:id` target (`pipeline_phases/actions.py`, `economy.py`). `navigation.failure_reason` can be overwritten by a movement code in the same tick (`pipeline_phases/movement.py:28-49`).
- `IntentResult` carries `source_kind`, `source_id`, `accepted` and `reason`, but no item. The eaten item is read from what left between the two states, as V4 already does.
- `SOURCE_DEPLETED` on an EAT at a corpse has three causes in code order: the kind taboo, the eater being more than 2 tiles away, and no edible food left (`core_actions.eat_at_corpse_update`, `corpse_meal`). The observer can tell them apart by asking in the same order.
- `known_place_of(..., accept=f)` calls `f` on every place that passed the body's own usability filter. A collecting `accept` therefore lists all known usable food through the public reader, with no edit to `known_places.py`.
- The faction is the only culture there is: `culture_taboos_of` is marked a STAND-IN that reads the faction record.

## 3. Import and size limits

- Observability may import the engine only through the `Kernel` facade (import-linter `c02`, `test_phase18_import_boundaries.py`). It may import `src.ai.goals`; `starvation_record.py` already imports `src.ai.goals.ways` so that the record and the scorer ask one module. The food and refusal reads follow that precedent.
- `src/engine/kernel.py` is 1357 lines and its module-length ceiling is 1357. One added line needs recorded raises of three ceilings: module, class and `_phase_observability`.
- The hot-path contract forbids file writes on the tick path (`docs/architecture/observability_hot_path_safety_contract.md` section 3). `BoundedObservabilityQueue` + `QueueDrainWorker` is the repo's route, as `GoalChoiceTraceWriter` uses it.
- `docs/engine/contracts/observability_contract.md`: section 3, structures must not grow with the run; section 5, an observer error must not stall a tick; section 7, process-wide ledgers are reset by a second kernel. A per-recorder instance avoids the last one.
- `EventRecorder` is built per kernel in every mode, and `shutdown()` is called in every mode. `reset_run_state` runs in every mode too, so `current_watch()` is set in OFF.

## 4. STOP list check

None of the planned files is on the list (R3a, 8b, lane B, plus `src/content/repository.py`). `src/engine/kernel.py` is not on it, but it is not in the dispatch's expected files either, so it is called out in the plan. No PR was open on 2026-12-20 20:40.

## 5. Overlap with TCK-20261029-RUN-LEDGER-CANNOT-SHOW-NEED-HARM-SHORT-OF-DEATH

| its counter | state |
|---|---|
| 1 sleep-debt collapses | done since: `SleepLedger` counts `collapses` per species in its tally (TCK-20261212, #1113), in every mode except OFF |
| 2 ticks at the starvation line | done since in `RunLedger` (`starving_ticks`, V9, #1101), except the distinct-body count |
| 3 ticks at the escalation onset | missing |
| paired base/new output | missing |

Up and down crossings of three lines give counters 2 and 3 and the distinct-body counts exactly, with no per-tick rows.

## 6. Other overlaps

- `starvation_death_record` (H6) judges ways since the last meal, at death. The new record describes food at the crossing. Neither replaces the other.
- TCK-20261123 (itinerary) reads replay chunks, which kits turn off. It can take its meal, refusal and killer moments from this record.
- The spy-plugin library ticket is named in this ticket but is not on main.
- `docs/observability/starvation_watch.md` settings live in `config/simulation_quality/`.

## 7. Cost (inference, not measured)

q128's plain 7200-tick runs took about 150-530 s, so 20-70 ms per tick; 3% is at least 0.6 ms. The per-tick work is one pass over roughly 40-70 bodies comparing hunger, death record and target tile. The perception reads run only at a starving crossing. AC2 measures it.
