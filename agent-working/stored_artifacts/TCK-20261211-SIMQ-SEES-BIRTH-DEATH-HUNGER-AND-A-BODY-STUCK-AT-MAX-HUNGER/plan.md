---
status: historical
layer: simulation
authority: P1
audience: agent
ticket_id: TCK-20261211-SIMQ-SEES-BIRTH-DEATH-HUNGER-AND-A-BODY-STUCK-AT-MAX-HUNGER
artifact_type: plan
phase: done
date: 2026-12-11
tags: []
---

# Plan: SimQ sees birth, death, hunger and a body stuck at max hunger; the SURVIVAL pillar

Plan only, no code; the branch starts off main after #1100 (PR1b) merges. Facts are from reads (inspected): `extraction/lifecycle.py`, `event_shapers.py` (DeferredInstrumentationShaper L1104+), `core/death_cause.py`, `core/spawn_source.py`, `observability/run_ledger.py`, `starvation_record.py`, `rpg_gate_metrics.py`, `tests/architecture/test_rpg_gate_validity_rows_have_kernel_positives.py`, `engine/starvation.py`, and the weights/pillar structure of PR #1099/#1100.

## 1. Event fields (each gets an event-ledger doc entry and a weight row)

| Event | Today | New payload | Producer |
|---|---|---|---|
| `demographic_birth` | `{kind}` | `{kind, source (SpawnKind: BIRTH / AUTHORED_ARRIVAL / RISEN / INITIAL), parent_ids, rule_kind, rule_id, source_corpse_id}` from the add's `SpawnSource` (`update.entity_spawn_sources`) | both paths: `DeferredInstrumentationShaper` (live, flag `ENABLE_PUSH_EVENT_SHAPERS_PHASE2`) and `lifecycle.spawn_events` (rollback). A test pins that the two paths emit the same payload. |
| `demographic_mortality` | `{kind}`, only a despawn with no combat attacker | `{kind, cause (DeathCause value), last_attacker_id, hazard_kind}` from the entity's typed `death_record` (the lifecycle resolver wrote it; never inferred from hp or hunger) | the same two paths. To confirm in the first implementation step: whether a starvation death reaches this branch (a body that dies in place and is removed later); if not, the cause is also stamped on `entity_killed`'s sibling `starvation_death` (below). |
| `meal_eaten` (new, INFO) | none (the audit's gap #3) | `{eater_id, kind_group, source_kind (node / carcass / inn / shop...), food_class, hunger_before, hunger_after, tick}` from an accepted EAT transfer with the eater's prior and current hunger | extraction (economy/transfer path), not the vitals path: vitals events are off in LIGHT and LONG_RUN, and SimQ must see meals in every mode it runs. Producer choice settled by reading in the first step; requirement: emitted in every SimQ mode. |
| `starvation_stage_entered` (new, WARNING) | none | `{entity_id, stage (weakened 85 / starving 95), hunger, hp, ticks_since_last_meal}` once per episode (cleared by a meal) | a small observer beside `StarvationRecorder` (same prior/current/update inputs; reads `engine/starvation.py` lines, not constants of its own) |
| `starving_ticks_milestone` (new, WARNING) | none | `{entity_id, ticks_at_starving_line, ways_attempted_since, k}` when a body's streak crosses K/4, K, 2K... | the same observer (the streak is the run-ledger counter of section 2) |
| `starvation_death` (new, WARNING) | `StarvationDeathRecord` exists as a gate record, not a SimQ event | the record's key fields (`hp_lost_by_source`, `ways_in_reach`, `ways_attempted`) as a bus event | `StarvationRecorder._death` already builds it: also return it as a SimQ event |

All carry severity high enough to survive the recorder's DEGRADED and PRESSURE modes where the ledger-class records do (WARNING); `meal_eaten` and births are INFO like today's lifecycle events.

## 2. Run-ledger counters (per run, reset at `reset_run_state`, written once in the tally; no authoritative state)

- `starving_ticks|group`: entity-ticks at or above `STARVING_LINE` (95), by kind group.
- Per body, bounded (a dict of live streaks, cleared on a meal or death): `streak` (consecutive ticks at the starving line), `last_meal_tick`, `attempts_in_streak` (accepted or rejected food transfers, and search marks, since the streak began). The tally carries only the closed or still-open streaks above K (with a cap of 20 examples), the longest streak by group, and `meals|group`, `meal_ticks|group` (for meals per body-day).
- Births by source and group already exist (`adds`); deaths by cause already exist (`deaths`). New: `births|group|source|has_parents`.

## 3. Gate row V9, with K in data/

- **Rule:** no living body stays at or above the starving line for more than K consecutive ticks while making no attempt to eat (no accepted or rejected food transfer and no search mark in that window). "Attempt" is deliberate: a world with no food at all and a body that tried everything is V3's business and is not a V9 violation; an orc that idles at hunger 100 is.
- **K** lives in `data/content/observability/starvation_watch.yaml` (`stuck_ticks: 1500`, a quarter of `death_ticks` 6000, so a body is flagged long before it dies; a note says why), loaded like the other content settings. Never a constant in code; `rpg_gate_metrics.py` (hashed by the harness) reads the value from the ledger's tally, so a K change shows in the run, not in the metric definition.
- **Row:** `V9` in `rpg_gate_metrics._validity_rows`: `violations` = bodies with a streak above K and `attempts_in_streak == 0`, `oracle` = the rule text, up to five examples. A run without the ledger is `no-data`, never zero (the existing `GateDataMissingError` path).
- **Required validity + kernel positive:** `tests/simulation_quality/rpg_gate/config.yaml` lists V9 as required, and `kernel_positives.yaml` gets a test that forces a violation through `build_kernel` and asserts `violations > 0` on the emitted row (the lint in `tests/architecture/test_rpg_gate_validity_rows_have_kernel_positives.py` requires it).
- **Orc test case:** (a) kernel positive: a small world, one body at hunger 100 with no reachable food and its search closed, K lowered by the test's own settings file, N ticks: `violations >= 1`; a fed twin (food in reach): 0; a body that tries and fails: 0. (b) The real case: the S2b-i head arm's crowded_frontier orcs 34/37/38 (about 3100 ticks at hunger 100) must read V9 > 0 on that tree and 0 on lane A's starving-body slice tree. (b) needs one measurement run per tree (host slot, S9 note, the seed and world named by rpg-planner); I will not run it without the GO.

## 4. The SURVIVAL pillar (graded, owner #1093 7608586379)

- **Structure (from PR1/PR1b):** `pillars.yaml` entry `SURVIVAL` (`scorer: table`, `min_events: 3`), one `PillarId.SURVIVAL` line, rows in `scoring_weights.yaml`, a `profiles/default.yaml` weight 1.0. No scorer class: it is a table pillar, so every rule must be an event row (the `TableScorer` refuses state rules, as PR1b built it).
- **Rows (event, rule, weight tier):**
  - `meal_eaten` / `fed`: routine (+1)
  - `demographic_birth` / `population_renewed`: notable (+3)
  - `starvation_stage_entered` / `hunger_weakened` and `hunger_starving`: fault (-2 weakened, -8 starving); two rows, split by two event types if the stage must score differently (`starvation_stage_entered` carries the stage; to avoid a payload-conditional weight the observer emits `hunger_weakened_entered` and `hunger_starving_entered` as two types: settled when I see the shaper)
  - `starving_ticks_milestone` / `stuck_at_max_need`: dormancy-class (-15) per milestone (K/4, K, 2K...: a bounded count per body, so a long stall costs more but not without bound; the per-event cap of PR2 applies)
  - `starvation_death` / `starved`: fault (-8)
  - `demographic_mortality` stays in WORLD (`natural_lifecycle`); not double-scored here.
  - **Shelter pressure** (`rest_refused`, `lodged`, `left_lodging`) comes with the inns gap ticket; the rows are added there. Until then they are not listed (no row for an event nobody emits).
- **Weights:** categories as in the weights plan (routine 1, notable 3, fault -8, dormancy -15). If PR2 (categories, measured rate) has landed when this starts, the rows use categories and the measured `rate` from a run; if not, the rows carry explicit numbers equal to those tiers, with a `category:` comment, and PR2 converts them. No per-weight tuning either way. Rate normalisation: SURVIVAL uses whatever the pillar formula is at that time (today `raw / D_p`; after PR2 `H * sum / (D_p * V_p)` with `V_p` from the rows' rates), with no pillar-specific constant.
- **8-seed anchor:** the pillar enters every anchor key as `no-data` (below `min_events`) except worlds with hunger. The re-anchor targets only the corpus keys whose worlds have a food loop (the corpus registry marks them; about a dozen of the 81 keys), 8 seeds each at 200t/500t, by `simq_reanchor` with two identical audit_mode runs per key, a provenance table and the owner ruling per `baseline_change_policy.md`. A host budget is needed: I will send the key list and tick count after a dry list from the registry, and ask for the slot then.

## 5. Event-data checks for the E2E and gate reads (assert on event data, not only grades)

1. V9 (above), exact, in every gate run.
2. Gate outcome rows (never grade): `O8.meals_per_body_day` by group (meals / (alive entity-ticks / ticks per day)), `O9.births_by_source` and `O9.deaths_by_cause` by group, `O10.longest_starving_streak` by group. Declared row sets (value 0 when silent), per the gate's rule.
3. An E2E read (`tests/simulation_quality/`, one corpus world with hunger, 200t): asserts `meal_eaten` count > 0, every `demographic_birth` has `source`, every `demographic_mortality` has `cause`, and that `starvation_stage_entered` precedes any `starvation_death` for the same body (an invariant over event order).
4. Anomaly pair: a SURVIVAL grade of A or better while V9 > 0 in the same run is reported (SimQ and the gate disagree).

## 6. Report-only rows (no grade, same decision)

- **Goal variety:** ticks by held goal kind, by kind group, from a run-ledger counter (needs the held goal kind readable from the entity; read in the first step), reported as a normalised entropy.
- **Reflex share:** reflexes fired / decisions, from the reflex trace when `OBS_GOAL_CHOICE_TRACE` is on, else from a ledger counter at the reflex call site. Both are `O` rows in `rpg_gate_metrics` (outcome, never fail, `k` and `floor` declared) and are printed in the SimQ report's "context" block; neither enters a pillar.

## 7. Test scope

- New: payload tests for the three changed/new event families (live and rollback path equal); ledger counter tests (streak, reset on meal, attempt resets, cap on examples); V9 kernel positive and the fed/trying negatives; the V9 `no-data` path; SURVIVAL rows through `TableScorer` (each row scores, the dormancy milestone is bounded); the E2E read; `pillars.yaml`/`PillarId` agreement already enforced by PR1b's test.
- Existing, run before the S10: `tests/simulation_quality/` (all), `tests/architecture` (the kernel-positive lint), `tests/unit/observability`, `tests/unit/tools` (gate and pins), the tests naming `rpg_gate_metrics`, `run_ledger`, `starvation_record`, `event_shapers`, `extraction/lifecycle`; the whole `tests/unit`, `tests/integration`, `tests/mechanic_scenarios`, `tests/tools` trees (value-change rule); mypy, `make code-health`; the mechanism-registry pins (new src files raise `scope_files`/`unbound_files`: ruling asked up front, not at CI). Docs: `docs/event_ledger/` entries for each new or changed event (the schema of `entity.yaml` first), the gate metrics doc (V9, O8-O10), the SimQ contract §7.1 walk-through used once as the worked SURVIVAL example, `docs/observability/` where the ledger is documented.
- Kit: the PR1 kit shape (mypy first in a clean env, versions STOP, busy gate, `-n 1`, junit), a v3 with the added test dirs; sha sent for a GO before any run.

## 8. How it lands relative to lane A's starving-body slice

- **V9 lands first, or at the same time, never after:** lane A's slice (the starving body widens its search and may search at night) is what should make V9 go quiet on the orcs. With V9 on main first, lane A's PR shows the flip from V9 > 0 (S2b-i head arm) to 0 (its tree) as its own signal and revert test.
- **No behaviour change from this ticket:** it adds events, counters and rows, and a pillar that is no-data until hunger worlds produce events. A V9 hit on a main run is a finding for lane A, not a failure of this PR: V9 is a validity row of the gate harness, which lanes run; CI does not run the gate. The corpus grade tests do not move except the SURVIVAL columns (new, anchored by the 8-seed step).
- **Order inside the ticket:** (1) events + ledger counters + V9 + kernel positive (no grade effect, can merge alone); (2) SURVIVAL pillar rows + E2E read; (3) the 8-seed anchor for SURVIVAL; (4) report-only rows. Each is its own commit; (1) and (2) can be separate PRs if the first is wanted by lane A sooner.
- **Revert:** each commit reverts alone; the pillar is removed by deleting its `pillars.yaml` entry, its rows and its enum line (the PR1b test names any leftover).

## 9. Open questions for rpg-planner (design, not code)

1. V9's "attempt" definition (transfer attempts and search marks): too narrow if a body walks toward known food for many ticks without a transfer; K = 1500 a quarter of death_ticks is my default.
2. Whether `hunger_weakened_entered` and `hunger_starving_entered` should be two event types (payload-free weights) or one with a stage and a hand scorer (the table scorer cannot weight by payload).
3. Whether SURVIVAL scoring births at all belongs here (WORLD already scores them).
