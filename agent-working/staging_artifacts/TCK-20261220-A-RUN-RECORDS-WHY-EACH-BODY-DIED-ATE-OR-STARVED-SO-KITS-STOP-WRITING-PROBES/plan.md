---
status: active
layer: observability
authority: P1
audience: agent
artifact_type: plan
ticket_id: TCK-20261220-A-RUN-RECORDS-WHY-EACH-BODY-DIED-ATE-OR-STARVED-SO-KITS-STOP-WRITING-PROBES
date: 2026-12-20
tags: [observability]
---

# Plan v2: the cause record and its reader

Facts and file references: `investigation.md`. Tests: `test_plan.md`. No code before rpg-planner approves. v2 takes in the architecture review of v1 (section 10).

## 1. Decisions

**D1. A separate observer with its own switch.** `CauseRecord` is on only when `OBS_CAUSE_RECORD_DIR` (or the `SIM_` / `RPG_` prefix) names a directory. It is off by default in every mode and works the same in every mode, OFF included. It writes `<dir>/cause_record_<run_id>.jsonl`. One setting says both "on" and "where", so a kit cannot turn it on without a place to write. A missing settings file or an unusable directory raises when the kernel is built, before tick 0: an explicit request must not fail silently. If the file name is taken (the scenario restore route builds a second kernel with the same run id), the next free suffix `_2`, `_3` is used; nothing is overwritten. It is an explicit opt-in diagnostic, so it also runs under a zero-budget profile where the ledgers stay silent; the doc page says so.

**D2. One instance per `EventRecorder`.** The recorder is per kernel, so a second kernel in the process cannot reset it. No class-level state. It is opened only in `EventRecorder.for_run`, which the kernel uses; the campaign orchestrator's own recorder never opens one. Settings are loaded and the file opened before the recorder is built, so a raise leaves no drain thread behind. It loads its own watch settings (`load_watch_settings`) and raises if they are absent, because `current_watch()` is process-wide.

**D3. One line in the kernel.** `_phase_observability` calls `self._event_recorder.observe_causes(prior_state, self._state, update)` before its OFF return. With the switch off this is one `None` check. Three length ceilings in `codebase/baselines/code_health_exceptions.jsonl` rise by one: the module (1357), class `Kernel` (1316) and `_phase_observability` (131). The PR states it; no lines are joined to avoid it.

**D4. Engine reads live in `src/ai/goals/food_observation.py`.** Its nearest precedent is the observer-only `true_ways_in_reach` in `ways.py`; no scorer calls it, and its docstring says so. It holds only reads that need an engine verdict and is not imported from `goals/__init__.py`. Nothing written, no RNG. EAT and loot verdicts read the prior state, as the engine did:
- `known_food(entity, state)`: every place the body remembers and can use as food (`known_place_of` with a collecting `accept`), nearest first;
- `refused_carcasses(entity, state)`: remembered carcasses whose kind `refuses_body_kind` forbids;
- `corpse_meal_refusal(entity, corpse, state)`: `food_taboo`, `out_of_reach` or `nothing_edible`, built from `refuses_body_kind`, `corpse_meal` and `EAT_AT_CORPSE_REACH`; `unexplained` (counted in the footer) when none fits;
- `hunger_corpse_target(entity, state)`: the corpse the body's current hunger objective names, or None, read as `eat_at_hunger_corpse` reads it;
- `PRESSING_HUNGER`: the escalation onset times the hunger line, from `need_pull`, so 57 is typed nowhere;
- `loot_refusal(entity, update, state)`: the corpse the router would ask about and the units of meat `corpse_take` leaves on it, or None. It mirrors `_target_at`: this tick's `target_set` before the stored target; a node or ground item on the tile wins; the mapped corpse first, the others only when that one is refused whole;
- `identity_of(entity)`: species and culture id. Culture is the faction, through the same resolver the taboos use.

**D5. Shared rules are moved, not copied.** `RunLedger._items_that_left` and the attack predicate in `_count_attacks` move to `src/observability/tick_facts.py`, and `RunLedger` calls them there. The record's attack rows are then the gate's rows by construction. `is_meal` and `EAT_SOURCES` are used as they are.

**D6. Writes are off the tick path.** Rows go to a `BoundedObservabilityQueue` (100,000) and a `QueueDrainWorker` serialises and writes them, as the goal-choice trace does. Dropped rows are counted. At close the worker is stopped, the rest drained, and the footer written directly, not through the queue. `QueueDrainWorker.stop()` gives up after 1 s without saying so, so the footer also carries `rows_enqueued`, `rows_written` and `write_failures`.

**D7. A partial record never reads as zero.** The first row is a header, the last a footer with counts per row type, `rows_enqueued`, `rows_written`, `write_failures`, `dropped`, `errors`, `unknown_deaths`, `unknown_killers`, `unsourced_meals`, `unresolved_eat_targets` and `unexplained_refusals`. An exception in `observe` is logged once, counted in `errors`, and never reaches the tick. The reader refuses a file with no footer, with `dropped`, `errors` or `write_failures` above 0, or with enqueued and written counts that differ, unless `--allow-incomplete` is given.

**D8. Settings** are in `config/simulation_quality/cause_record.yaml`, beside `starvation_watch.yaml`: `hunger_sample_every: 50` and `food_reach_tiles: 20` (the scavenge radius). The dispatch said a `data/` file. `config/simulation_quality/` is where the observers' settings live, and it keeps an observer setting out of the content tree.

## 2. Rows

JSONL, sorted keys, ordered by tick, then row type, then eid. Only the header carries the run id, so two runs of one seed give equal rows.

| type | when | fields |
|---|---|---|
| `header` | first | schema version, run id, seed, settings, the three line values |
| `body` | a body first appears | eid, species, culture, kind group, hunger |
| `death` | a `death_record` first appears, or a body is removed | eid, species, culture, cause, hazard kind, `killer` {eid, species, culture} for COMBAT and DEFEAT (from the prior state, else its cached `body` identity), `last_attacker` eid for other causes, hunger |
| `meal` | `is_meal` is true | eid, hunger before/after, `ate` (food items only, so other goods that left the pack that tick do not count): a list of {way, item, and: corpse id + dead eid + species, or node id + kind, or building id + kind} |
| `refusal` | see below | eid, hunger, verb `eat` or `loot`, target, reason, `basis` |
| `line` | hunger crosses a line, up or down | eid, line (`pressing` 57, `weakened` 85, `starving` 95), direction, hunger |
| `food_known` | upward starving crossing | eid, `ways` (what its pull judges open), `carried`, `places` {id, kind, distance, last seen, in reach}, `nearest_in_reach`, `refused_carcasses` |
| `hunger` | every N ticks | {eid: hunger} of living bodies |
| `attack` | the gate's attack rows | attacker and victim {eid, species, person}, hit or kill, damage |
| `footer` | close | last tick and the counts of D7 |

**Refusals**
- `emitted`: the typed reason in `update.rejection_events`: action kind `EAT`, or a target starting `CORPSE:`. One row each. The other two places are wrong sources: a later movement code can overwrite `navigation.failure_reason`, and an intent result does not say whether a `TOWN_SERVICE` was a meal, a bed or a repair.
- `derived`: the observer's own verdict. Two cases: an EAT that ended `SOURCE_DEPLETED`, split by `corpse_meal_refusal`; and a loot refusal from `loot_refusal`. The failed EAT wipes its own payload, so its corpse comes from `hunger_corpse_target`; when that names none, the target is null and counted. The loot row means "the router would refuse this": it has no distance test, so the row carries `distance` and `arrived`. It is a standing state, so it gives at most two rows per body and corpse: when first asked, and when first asked on arrival. The set behind that is pruned when either is gone.
- Ruling 7887024436 point (a) named `INTERACTION_RESET` for loot. The code never reaches it on a taboo refusal (investigation F2), so the loot case is read from the target tile instead. No listed file is touched.

`food_known` lists only what the body remembers and can use. A source in the world that it has not perceived does not appear. Living prey appears only as the `HUNT_EAT_RAW` way.

## 3. Reader

`tools/rpg_measure/cause_record_reader.py`, standard library only, like `replay_reader.py`. As functions and as a CLI:

| command | answers |
|---|---|
| `trail --entity E` | one body's rows in tick order |
| `deaths [--entities ..]` | by cause, victim and killer kind and culture |
| `meals [--entity E]` | by way and by what was eaten |
| `refusals` | by body, reason and basis, with the first tick |
| `starvers` | bodies at the starving line, with food in reach or not |
| `need-harm` | per species: entity-ticks and distinct bodies at each line |
| `compare BASE NEW` | `deaths`, `meals` and `need-harm` side by side |

## 4. Second consumers

1. The RPG behaviour kits, starting with rpg-planner's AC5 re-run; and testing's spy-plugin library (kit #2), whose reader spy calls this reader.
2. TCK-20261123 (itinerary): meal, refusal and killer moments, which replay chunks do not name.
3. SimQ's SURVIVAL pillar, later and out of scope: it scores `meal_eaten` and need deaths today and cannot tell what was eaten or refused.

## 5. TCK-20261029: fold in and close with this PR

- Counters 2 and 3 and the distinct-body counts come from `need-harm`; the base/new view comes from `compare`.
- Counter 1 already exists in `SleepLedger`. It stays there, and is not available in OFF mode.
- `paired.py` is not edited. If rpg-planner wants the counters inside the paired output, 1029 stays open for that part only.

## 6. Steps

1. `tick_facts.py`: move the two rules; `RunLedger` tests stay green with no edits to their expectations.
2. `food_observation.py` with unit tests.
3. Settings file and loader; `ObservabilityConfig.cause_record_dir()`.
4. `cause_record.py`: rows, queue, header and footer.
5. Wire `EventRecorder` (open, `observe_causes`, close in `shutdown`) and the kernel line.
6. Reader and CLI.
7. Docs: `docs/observability/cause_record.md`; a pointer in `docs/guides/observability.md` and `tools/rpg_measure/README.md`; a new entry in `docs/parity_ledger/infrastructure.yaml`.
8. Scoped tests, then the host runs in `test_plan.md`, through the lead.

**Files.** New: `src/observability/{cause_record,tick_facts}.py`, `src/ai/goals/food_observation.py`, `config/simulation_quality/cause_record.yaml`, `tools/rpg_measure/cause_record_reader.py`, the doc page and tests. Edited: `src/observability/{run_ledger,event_recorder,config}.py`, `src/engine/kernel.py`, the ceiling row, the two doc pointers, the parity entry. `death_ledger.py`, `starvation_watch.py` and `extraction/hunger.py` need no edit.

**Scope guards.** No edit to a STOP-list file: stop and ask. No new reason code, event type or state field. No change to what the existing ledgers emit.

## 7. Acceptance criteria map

| AC | covered by |
|---|---|
| 1 hash-neutral | step 5, kernel twin test; host run H1 |
| 2 cost | host run H2 |
| 3 completeness | footer counts; host run H3 |
| 4 perception honesty | `known_food` test with an unperceived source |
| 5 reader | step 6; rpg-planner's re-run at verify |
| 6 settings in a file | step 3 |
| 7 unit and architecture tests | `test_plan.md` |

## 8. Questions for rpg-planner

- **Q1. Loot refusals from the target tile** instead of `INTERACTION_RESET` (F2). Recommended: yes; the other hook would record none of them. The row says whether the body had arrived, so q128's count (every time the router asked) and a stricter one can both be read.
- **Q2. The origin of carried food.** An item holds no origin, so a `CARRIED_FOOD` meal names the item but not the body it came from. q128 section 2 counted people-meat eaten from the pack. Recommended: add one `loot` row per accepted CORPSE transfer (corpse, species, food taken), so the reader can say which bodies the meat may have come from. It is a small addition to scope 1, so it is yours to accept; the plan leaves it out until then.
- **Q3. Close TCK-20261029 as in section 5?** Recommended: yes.

## 9. Revert

Revert the commits. No state, schema or data migration. With the switch off, the runtime difference is one `None` check per tick.

## 10. Architecture review of v1: NEEDS_CHANGES, all findings taken

| finding | change |
|---|---|
| 1 HIGH: a failed EAT's corpse id is wiped before the observer runs | `hunger_corpse_target`, with a counted null |
| 2 HIGH: wrong source for emitted refusals | `rejection_events` |
| 3 the loot read is not the router's question | `loot_refusal` mirrors it; `distance` and `arrived` in the row |
| 4 rows lost at shutdown uncounted | D6, D7 counts |
| 5 opening order, other recorders, restore | D1, D2 |
| 6 no source for the pressing line; global watch settings | D2, D4 |
| 7 three kernel ceilings | D3 |
| 8-12 notes | D1, D4, section 2; H1 must include a starving crossing |
| 13, 14 STOP list clean; size proportionate | none needed |

The two HIGH findings were checked again in the code (`actions.py:54-60` and the `payload_set={}` branch; `economy.py:171-177`). The reviewer judged no listed file is needed. v2 itself has not been re-reviewed by that reviewer.
