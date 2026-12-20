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

# Plan v1: the cause record and its reader

Facts and file references: `investigation.md`. Tests: `test_plan.md`. No code before rpg-planner approves.

## 1. Decisions

**D1. A separate observer with its own switch.** `CauseRecord` is on only when `OBS_CAUSE_RECORD_DIR` (or the `SIM_` / `RPG_` prefix) names a directory. It is off by default in every mode and works the same in every mode, OFF included. It writes `<dir>/cause_record_<run_id>.jsonl`. One setting says both "on" and "where", so a kit cannot turn it on without a place to write. A missing settings file, an unusable directory or an existing file raises when the kernel is built, before tick 0: an explicit request must not fail silently.

**D2. One instance per `EventRecorder`.** The recorder is per kernel, so a second kernel in the process cannot reset it. No class-level state.

**D3. One line in the kernel.** `_phase_observability` calls `self._event_recorder.observe_causes(prior_state, self._state, update)` before its OFF return. With the switch off this is one `None` check. `kernel.py` is at its length ceiling (1357), so the ceiling goes to 1358 in `codebase/baselines/code_health_exceptions.jsonl`, stated in the PR; no lines are joined to avoid it.

**D4. Engine reads live in `src/ai/goals/food_observation.py`.** This follows `ways.py`, which the starvation record and the hunger scorer share. Pure functions, nothing written, no RNG:
- `known_food(entity, state)`: every place the body remembers and can use as food (`known_place_of` with a collecting `accept`), nearest first;
- `refused_carcasses(entity, state)`: remembered carcasses whose kind `refuses_body_kind` forbids;
- `corpse_meal_refusal(entity, corpse, state)`: `food_taboo`, `out_of_reach` or `nothing_edible`, asked in the order `eat_at_corpse_update` asks;
- `loot_refusal(entity, corpse, state)`: the units of meat `corpse_take` leaves behind, or None;
- `identity_of(entity)`: species and culture id. Culture is the faction, through the same resolver the taboos use.

**D5. Shared rules are moved, not copied.** `RunLedger._items_that_left` and the attack predicate in `_count_attacks` move to `src/observability/tick_facts.py`, and `RunLedger` calls them there. The record's attack rows are then the gate's rows by construction. `is_meal` and `EAT_SOURCES` are used as they are.

**D6. Writes are off the tick path.** Rows go to a `BoundedObservabilityQueue` (100,000) and a `QueueDrainWorker` writes them, as the goal-choice trace does. Dropped rows are counted.

**D7. A partial record never reads as zero.** The first row is a header, the last a footer with counts per row type, `dropped`, `errors`, `unknown_deaths`, `unknown_killers` and `unsourced_meals`. An exception in `observe` is logged once, counted in `errors`, and never reaches the tick. The reader refuses a file with no footer, or with `dropped` or `errors` above 0, unless `--allow-incomplete` is given.

**D8. Settings** are in `config/simulation_quality/cause_record.yaml`, beside `starvation_watch.yaml`: `hunger_sample_every: 50` and `food_reach_tiles: 20` (the scavenge radius). The dispatch said a `data/` file. `config/simulation_quality/` is where the observers' settings live, and it keeps an observer setting out of the content tree.

## 2. Rows

JSONL, sorted keys, ordered by tick, then row type, then eid. Only the header carries the run id, so two runs of one seed give equal rows.

| type | when | fields |
|---|---|---|
| `header` | first | schema version, run id, seed, settings, the three line values |
| `body` | a body first appears | eid, species, culture, kind group, hunger |
| `death` | a `death_record` first appears, or a body is removed | eid, species, culture, cause, hazard kind, `killer` {eid, species, culture} for COMBAT and DEFEAT, `last_attacker` eid for other causes, hunger |
| `meal` | `is_meal` is true | eid, hunger before/after, `ate`: a list of {way, item, and: corpse id + dead eid + species, or node id + kind, or building id + kind} |
| `refusal` | see below | eid, hunger, verb `eat` or `loot`, target, reason, `basis` |
| `line` | hunger crosses a line, up or down | eid, line (`pressing` 57, `weakened` 85, `starving` 95), direction, hunger |
| `food_known` | upward starving crossing | eid, `ways` (what its pull judges open), `carried`, `places` {id, kind, distance, last seen, in reach}, `nearest_in_reach`, `refused_carcasses` |
| `hunger` | every N ticks | {eid: hunger} of living bodies |
| `attack` | the gate's attack rows | attacker and victim {eid, species, person}, hit or kill, damage |
| `footer` | close | last tick and the counts of D7 |

**Refusals**
- `emitted`: the typed reason the engine wrote. These are the failure reason of an EAT, and rejected transfers of the food sources or CORPSE. One row each.
- `derived`: the observer's own verdict. Two cases: an EAT at a corpse that ended `SOURCE_DEPLETED`, split by `corpse_meal_refusal`; and a loot refusal, where a living body's target tile holds a corpse and `loot_refusal` is not None. The loot case is a standing state, so it gives one row per body and corpse. The set behind that is pruned when either is gone.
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

- **Q1. Loot refusals from the target tile** instead of `INTERACTION_RESET` (F2). Recommended: yes; the other hook would record none of them.
- **Q2. The origin of carried food.** An item holds no origin, so a `CARRIED_FOOD` meal names the item but not the body it came from. q128 section 2 counted people-meat eaten from the pack. Recommended: add one `loot` row per accepted CORPSE transfer (corpse, species, food taken), so the reader can say which bodies the meat may have come from. It is a small addition to scope 1, so it is yours to accept; the plan leaves it out until then.
- **Q3. Close TCK-20261029 as in section 5?** Recommended: yes.

## 9. Revert

Revert the commits. No state, schema or data migration. With the switch off, the runtime difference is one `None` check per tick.
