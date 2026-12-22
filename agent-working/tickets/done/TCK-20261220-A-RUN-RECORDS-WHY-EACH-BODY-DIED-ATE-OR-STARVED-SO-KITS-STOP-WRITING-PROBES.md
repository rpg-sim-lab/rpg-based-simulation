---
status: historical
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261220-A-RUN-RECORDS-WHY-EACH-BODY-DIED-ATE-OR-STARVED-SO-KITS-STOP-WRITING-PROBES
phase: done
date: 2026-12-20
tags: [observability]
---

# TCK-20261220-A-RUN-RECORDS-WHY-EACH-BODY-DIED-ATE-OR-STARVED-SO-KITS-STOP-WRITING-PROBES

## Title
A run records why each body died, ate or starved, so kits stop writing one probe per question

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R3

## Estimate
files 36; src 401-800; layers 1

## Request Summary
lead-planner-u24 finding from the token analysis (owner #1093 7884003786: speed the process up). Today one RPG behaviour question costs 3-5 kit versions, because each kit writes its own probe to recover causes the run already knew. The people taboo alone needed 17 probe scripts and 15 kits (~4.3k lines). Examples from q128/q129 (2026-12-20): goblin eid 30's last meals and refusals, human eid 6's missing town meals and "food in reach" (not recorded, so it needed a run), and the killer of each fearing-side death. rpg-planner agrees and files it in-domain. Owner exception to the no-pickups rule (7609112756): YES, #1093 7884048859 (12-20). Lane B order: people-taboo PR, M1 HARD mid-run-spawned senses, this ticket, then testing's kit #2 (spy plugins; the library ticket TCK-20261220-THE-CELLS-STAGE-RUNS-SPY-PLUGINS-... has a reader spy for this ticket's reader).

What exists, so this ticket only adds the gaps:
- `LifecycleComponent.death_record` holds cause, tick, last attacker and hazard kind for every death (src/observability/death_ledger.py reads it).
- `meal_eaten`, `hunger_weakened_entered` and `hunger_starving_entered` events (src/observability/extraction/hunger.py) carry kind group, the hunger drop and the eating way (`sources`), but not what was eaten (carcass species/eid, node, town meal).
- Run ledger starving milestones (docs/observability/starvation_watch.md, gate row V9).

Dispatch (2026-12-20): moved from u24 lane B to the ubuntu agent-working seats (owner #1093 7887010239; rpg-planner dispatch and STOP list #634 7886971092; refusal and AC5 rulings #634 7887024436). Plan stage only until rpg-planner approves. Approved to code with conditions 2026-12-20 (#634 7887781326); they are in plan.md section 11. Three additions to the scope below come from it: loot refusals read from the target tile, one loot row per accepted corpse transfer, and the food_true row. TCK-20261029 stays open.

## Scope
1. One per-body cause record, built by READ-ONLY observation of the states the run already produces, in every observability mode kits use (including OFF/LIGHT), written as one file per run:
   - each death: tick, cause, killer eid + kind + culture for ALL victims (not only humans), hazard kind;
   - each meal: tick, way, and what was eaten (carcass of species/eid, node id/kind, town/inn meal, carried item), hunger before/after;
   - each refused take or meal with its reason (e.g. the people taboo, a food taboo);
   - hunger sampled every N ticks (N in a data file, #715 6997644382), plus the weakened/starving line crossings;
   - at each starving-line crossing: the food the body knows of and the nearest edible source within reach (distance, kind), as the body's own perception sees it, not as the omniscient world sees it;
   - eids on both sides of every predation/attack row the gate already counts.
2. A reader in tools/rpg_measure that answers the usual kit questions from that file (trail of a body, deaths by cause and killer kind, meals by source, starvers with food in reach), so a kit calls it in one line instead of a new probe.
3. Docs: docs/observability/ page for the record and its reader; parity entry in infrastructure.yaml.

## Out of Scope
Any behaviour change. New durable entity/world state: the record is an observation output, not simulation state. SimQ pillars reading it (later). Replay/itinerary readers (TCK-20261123-AN-ENTITY-ITINERARY-IS-READ-FROM-A-RUNS-REPLAY-CHUNKS-EVENTS-AND-DEATH-LEDGER covers replay; reuse its shapes where they fit).

## Acceptance Criteria
1. Hash-neutral: for crowded_frontier s42 and frontier_living_world s456 at 1000 ticks, the state hash every 100 ticks and the final hash are equal with the record on and off.
2. Cost: head/base tick time at or under the 3% bar (1.03) on the three gate worlds, with the record on in the mode kits use.
3. Completeness: every death in a 7200-tick gate run has a record with a killer or a non-combat cause (0 unknown), and every meal has a source (0 unknown).
4. Perception honesty: "food in reach" lists only sources the body knows of or perceives (test with a source the body cannot perceive).
5. Reader: re-answers the q128 questions (goblin eid 30's trail, human eid 6's meals, fearing-side deaths by killer) from one run's file, checked against the q128 console values.
6. The sample interval and reach radius live in a data file.
7. Unit tests per record type; an architecture test that the recorder never writes simulation state.

## Related Tickets
TCK-20261029-RUN-LEDGER-CANNOT-SHOW-NEED-HARM-SHORT-OF-DEATH (overlap: hunger short of death; close or fold at plan stage); TCK-20261123-AN-ENTITY-ITINERARY-IS-READ-FROM-A-RUNS-REPLAY-CHUNKS-EVENTS-AND-DEATH-LEDGER; TCK-20261211-SIMQ-SEES-BIRTH-DEATH-HUNGER-AND-A-BODY-STUCK-AT-MAX-HUNGER (done; source of the hunger events); TCK-20261219-PEOPLE-CULTURES-DECLARE-A-TABOO-ON-EATING-ANY-PEOPLE (the case that sized this).

## Related Docs
docs/observability/starvation_watch.md; docs/engine/contracts/observability_contract.md (budget); docs/engine/performance_contract.md; docs/mechanics/03_economic_laws.md 3.2.

## Related Stored Artifacts
Evidence of the cost: /mnt/data2/rpg-measure/people-taboo/ (probe scripts, kits v1-v5, verify kits).

## Related Code Areas
src/observability/death_ledger.py, src/observability/extraction/hunger.py, src/observability/run_ledger.py, src/observability/starvation_watch.py, tools/rpg_measure/.

## Assumptions / Open Questions
- Whether the record hangs off the event extractor (already in every mode SimQ runs) or a separate lightweight observer is a plan decision; design-fit review at plan stage (a reusable mechanism).
- "Food in reach" must reuse the body's perception query, not a new world scan; if that costs too much, sample it only at line crossings.

## Durable state, lifecycle and clocks
None in the simulation. The record is a per-run output file; lifecycle = the run's output folder.

## Problem
Kits recover causes by writing new probes each time because the run does not record what was eaten, refused, or in reach, nor a killer for every victim, in a form a kit can read.

## Approach
Extend the existing read-only extraction with the missing fields; write one per-run file; add a reader; prove hash-neutral and under the tick bar.

## Revert Path
Revert the commits; no state or data migration.

## Implementation Notes

### Handover to u24 (2026-12-21)

The ubuntu host is being wound down (owner decision #1093 7898379701). Branch `aw-run-cause-record` carries the work; the head sha is in the planner's hand-back message and `git log` (the last code commit is be069cfb9, the one after it adds this section).

**Done**
- Plan steps 1-6 (plan.md section 6): `src/observability/tick_facts.py`, `src/ai/goals/food_observation.py`, `config/simulation_quality/cause_record.yaml` and `cause_record_dir()`, `src/observability/cause_record.py`, `governor_transition_event` plus the `EventRecorder` and kernel wiring (kernel.py 1357 to 1344 lines, no ceiling raise), `tools/rpg_measure/cause_record_reader.py`. First code commit 71df6a8a4.
- Planner review fixes a-c at 8a811d9fb (accepted by the planner): (a) an unrecorded death stays in `unknown_deaths` after its body is removed; (b) `loot_refusal` reports the corpse at the targeted tile; (c) the loot row takes its food from `corpse_take(body, prior, corpse)` (`corpse_food_taken`) instead of a before/after difference. Point f: the four failing tests were fixture faults (goblins and humans both refuse people's bodies); the dead body is now a wolf.
- be069cfb9: allowlist entries (`tests/unit/engine/test_true_map_place_lookups_have_an_allowlist.py`, six OBSERVER entries), `tests/unit/ai/test_food_observation.py` (router agreement on five fixtures, person pin over every species, no-mutation), `tests/unit/observability/test_governor_transition_event.py`, `tests/architecture/test_cause_record_is_an_observer.py` (C4 included; a new file under the testing-planner's route, plan-listed, to be confirmed), `tests/integration/observability/test_the_cause_record_changes_nothing_through_the_real_kernel.py` (twin OFF and LIGHT, thread, two kernels).

**Left (in this order)**
1. The failing test below.
2. `tests/tools` reader tests (each command on a small hand-made file, with and without `taboo`; refused records; `need-harm` hand count).
3. Scoped runs: test_run_ledger, test_person_attack_kit, kernel and observability tests, test_phase18/19 import boundaries, `lint-imports`, `python3 -m codebase.health check` on the changed files (plain ruff is a ratchet and reports hundreds of old findings), mypy on changed files.
4. Docs: `docs/observability/cause_record.md` (culture = faction id; person = `is_person`, D43; `food_true` is TRUE and no scorer reads it; the zero-budget point of D1; a REMOVED row is not a death and the reader's `deaths` lists those rows apart; the corpse_take limit below), pointers in `docs/guides/observability.md` and `tools/rpg_measure/README.md`, a parity entry in `docs/parity_ledger/infrastructure.yaml`, one note line in TCK-20261029 (stays open), then `make knowledge-index-update`.
5. Hand-back message to the planner: sha, results, departures (death cause "REMOVED" and footer counter `removed_alive`; the allowlist entries; header echoes `meal_min_drop`; the architecture test file).

**Failing tests** (one): `tests/integration/observability/test_the_cause_record_changes_nothing_through_the_real_kernel.py::test_a_real_failed_eat_names_the_corpse_and_the_taboo`. It stages a hunger objective on a person's corpse at a living human's tile in `frontier_living_world` s42 and runs 6 ticks; no eat refusal reached the record. The staging is not understood (the objective may be replaced before the arrival step, or the corpse not found by the resolver); the code under test is not shown wrong. Fix the staging or drop the test and cover the path with the unit test `test_a_failed_eat_is_one_derived_row_with_the_reason_the_action_had`. All other tests above passed when last run (test_cause_record 30, test_food_observation 9, governor 3, architecture 4, integration twin/thread/two-kernel 4, allowlist 3, the three pre-push guards 44).

**H1-H3 plan** (test_plan.md rows 62-64; none has been run; simulation runs outside pytest wait for the lead's go via the planner)
- Script: `agent-working/stored_artifacts/TCK-20261220-A-RUN-RECORDS-WHY-EACH-BODY-DIED-ATE-OR-STARVED-SO-KITS-STOP-WRITING-PROBES/host_run.py WORLD SEED TICKS RECORD_DIR [off|on|both]` (mode OFF, pinned governor, sequential executor, audit mode; state hash every 100 ticks; wall time per arm). It is the 300-tick smoke script generalised; the 300-tick smoke (crowded_frontier s42) had equal hashes and footer counts of 0 for dropped, errors, unknown_deaths, unknown_killers and unsourced_meals.
- H1: `python3 agent-working/stored_artifacts/TCK-20261220-A-RUN-RECORDS-WHY-EACH-BODY-DIED-ATE-OR-STARVED-SO-KITS-STOP-WRITING-PROBES/host_run.py crowded_frontier 42 1000 /tmp/h1_cf` and the same for `frontier_living_world 456`. Pass: `hashes_equal True`, and at least one starving crossing (`line` rows) per world, else extend the run. Expected time: an estimate of 2 to 3 minutes per arm per world; memory a few hundred MB (estimate, not measured).
- H2: the three gate worlds, interleaved record-off and record-on arms on an idle host, repeated; compare the median `ratio` printed by `both` (pass at or under 1.03). The base is pinned to aaf658515: do not merge main into the branch before H1-H3.
- H3: `python3 agent-working/stored_artifacts/TCK-20261220-A-RUN-RECORDS-WHY-EACH-BODY-DIED-ATE-OR-STARVED-SO-KITS-STOP-WRITING-PROBES/host_run.py <gate world> <seed> 7200 /tmp/h3 on`, then read the footer: `unknown_deaths`, `unknown_killers`, `unsourced_meals` all 0 and `dropped`, `errors` 0. A nonzero number is reported with the rows behind it; the counter is not relaxed. Time is an estimate of 20 to 30 minutes.
- #1185 changes `src/engine/legality.py`, `movement.py` and `occupancy_snapshot.py`; recheck the branch (and the observer's reads of them) after it merges.
- H4 is the rpg-planner's q128 kit on the PR head on u24 (the reader's answers equal the kit's console).

### u24 lane B notes (2026-12-21)
- **Failing integration test, diagnosed (q171, q172):** the staged objective had no `target_position` and no ACTIVE status, so the arrival step found no tile to arrive at and never issued a task (eater task `ENTITY_ACT {}` on every tick, q171). A real scavenge step sets the position. With both set (ad706a3f7) the real pipeline reaches the corpse and a refusal row reaches the record (q172). It is a `loot` row, `basis: derived`, reason `food_taboo`, target `CORPSE:1000990`: the arrival step takes a corpse as a loot, not as an EAT task. The loot row is the real-kernel result for an arrival at a corpse, so the old expectation (an eat row) was incomplete, not wrong: the EAT-on-corpse path is also real (tasks with a `corpse_id` come from `eat_at_hunger_corpse` on arrival and `eat_at_corpse_in_place_update`, both routed by `_survival_action` to `eat_at_corpse_update`, which fails with SOURCE_DEPLETED on a taboo; rpg-planner accepted this, case (a)). The file now holds both real-kernel tests: `test_a_real_refused_corpse_names_the_corpse_and_the_taboo` (the loot row) and `test_a_real_held_eat_task_on_a_person_corpse_is_one_derived_eat_refusal` (a staged held EAT task, one derived eat row). q173: 6 collected, 6 passed. The observer was not shown wrong.
- **`refused_carcasses` is memory only:** it lists carcasses the body REMEMBERS (known places) whose kind its taboos forbid, so a corpse in sight but not yet in memory is absent from the `food_known` row (q172 tick 1: staged corpse, `refused_carcasses []`). This is the perception-honesty rule (AC4); the refusal itself is on the `refusal` row.

**Doc-page limit for corpse_take** (to put on the doc page, planner's wording): the loot row's food is the take rule on the prior state, not a measured transfer; an inventory-full rejection is excluded by the accepted flag, but a partial fit is not seen.

**Reviewers and approval**: rpg-planner and a fresh-eyes review. Approval: #634 7887781326. The STOP list (#634 7886971092, 7887024436) was not touched.

## Test Summary

Written during the work (not at close). Host runs, all at head a52261b08 unless noted:
- Scoped kit q181 (head ce47cb411, 5G cgroup cap): 5 failed, 2346 passed in 36 min (CPU-bound: 1919 s user, one core, 0 swaps, max RSS 1.3 GB). One red was mine (reader trail test expectation; fixed in a52261b08). Four were memory errors: two `test_phase9_mining` tests (duckdb OutOfMemory) and two `tests/architecture` tree scans (MemoryError).
- q184 (base 3d3ca9135) and q185 (head a52261b08) re-ran those four alone under the same cap: 4 passed each (14.25 s / 14.97 s, max RSS 1.00 GB). So they fail only when memory builds up over the full scope under the 5G cap, not from this change. Settled against main d78934927 by q199 (bvh_kit_v1): the two duckdb tests of the scoped runs (test_duckdb_worst_runs_query, test_duckdb_anomaly_summary_query) pass alone at head and at main, so those memory errors are accumulation over a long scope under the cap, not this change and not pre-existing reds. In q195 (chunked, one scope per directory, TasksMax infinity) the four heavy ids pass alone (q195 heavy 4 passed) and the two duckdb tests failed once with OutOfMemory in a 317 MB process, so the cause of the cap behaviour itself is still not measured.
- H1 (record on vs off in one process, 1000 ticks, hashes_equal True on both): q186 crowded_frontier 42 off 44.4 s, on 43.7 s, ratio 0.983, footer dropped 0, errors 0, unknown_deaths 0, 402/402 rows, 18 line rows; q187 frontier_living_world 456 off 76.6 s, on 77.5 s, ratio 1.012, footer clean, 340/340 rows, 46 line rows. Corpse food: q186 0 corpse meals and 5 loot refusals (food_taboo); q187 2 CORPSE_FOOD meals (small_plant_eater, dead eid 50, not a person) and 3 loot refusals. These ratios are not the H2 measure.
- H2 q189 (kit h2_kit_v1 sha 1fa941f5, base 3d3ca9135 vs head a52261b08, 3 interleaved pairs per gate world at seed 42, 1000 ticks, separate processes, 5G cap): H2 PASS; per-world median head/base crowded_frontier 1.0098, frontier_living_world 1.0092, urban_political 1.0128; overall median 1.0098 over 9 pairs, 0 bad rows (bar 1.03); pair range 0.9822 to 1.0225.
- H3 q188 (kit h_kit_v1 sha 0ea8c2f4, crowded_frontier 42, 7200 ticks, record on): rc 0, max RSS 161 MB, 980/980 rows, dropped 0, errors 0, unknown_deaths 0, unknown_killers 0, unsourced_meals 0, unexplained_refusals 0, 154 line rows. Evidence dirs h1a, h1b, h3 under /mnt/data2/rpg-measure/cause-record/ stay until the PR merges.
- CORRECTION (written while the work ran): the base 3d3ca9135 used by q184, q185 and H2 q189 is my own merge commit "Merge origin/main into rpg-cause-record", which already holds an earlier cause_record.py and food_observation.py; it is not on main. The real merge-base is d78934927 (#1187). q184, q185 and q189 are kept as history, not evidence. H2 evidence is the re-run q200 (h2_kit_v1, base d78934927); the cap-artefact claim rests on q199 (bvh_kit_v1, base d78934927). H1 and H3 are unaffected (record off vs on within one head). Rule from here: every BASE_WANT is checked with `git merge-base --is-ancestor <base> origin/main`.
- INFRA-443 set to verified on these runs (re-check after q199/q200). H4 (q128 kit ed199e24) runs at the PR head, rpg-planner.

- Push: rpg-planner decision (#1045 7580614369). origin/main d7e2567c0 merged into the branch; the PR head is the merge.
- mechanisms.yaml (rpg-planner's ruling): `src/engine/known_places.py::remembered_places_of` added to the known_places entry's implemented_by, one "Observer reader, 2026-12-21" sentence appended to its verified note, and the five docs/brainstorm/mechanism_* views regenerated with their make targets (mechanism-registry-validate: OK, 113 mechanisms). Changed-code advisory (report-only) output: "0 drift finding(s), 1 implemented_by replacement(s)": known_places, the entry's implemented_by list now also names remembered_places_of (an addition to the existing list, nothing removed).

## Files Changed
- New src: `src/observability/cause_record.py`, `src/observability/tick_facts.py`, `src/ai/goals/food_observation.py`, `tools/rpg_measure/cause_record_reader.py`.
- Changed src: `src/engine/known_places.py` (`remembered_places_of`), `src/engine/kernel.py`, `src/observability/{config,event_recorder,events,run_ledger}.py` (hooks and the off-by-default switch).
- Config and docs: `config/simulation_quality/cause_record.yaml`, `docs/observability/cause_record.md`, `docs/guides/observability.md`, `docs/parity_ledger/infrastructure.yaml` (INFRA-443 verified), `docs/performance/wall_clock_inventory.{json,md}` (tool-regenerated), `registries/mechanisms.yaml` and `docs/brainstorm/mechanism_verification_view.md`, `tools/rpg_measure/README.md`.
- Tests: `tests/unit/observability/test_cause_record.py`, `tests/unit/ai/test_food_observation.py`, `tests/unit/engine/test_remembered_places_of.py`, `tests/tools/test_cause_record_reader.py`, `tests/integration/observability/test_the_cause_record_changes_nothing_through_the_real_kernel.py`, `tests/architecture/test_cause_record_is_an_observer.py`; pins and allowlists adjusted: `tests/unit/tools/test_mechanism_registry_completeness_check.py` (430 -> 431 files, 283 -> 284 unbound, ruling (b)), `tests/unit/engine/test_true_map_place_lookups_have_an_allowlist.py`, `tests/unit/observability/test_governor_transition_event.py`.
- Rides along: the done SimQ nightly ticket (#1187 demo run ids).
- Stored artifacts: `agent-working/stored_artifacts/TCK-20261220-A-RUN-RECORDS-WHY-EACH-BODY-DIED-ATE-OR-STARVED-SO-KITS-STOP-WRITING-PROBES/` (plan, investigation, test_plan, host_run.py).

## Completion Summary
Delivered as PR #1192: an observer, off unless `OBS_CAUSE_RECORD_DIR` is set, that writes `cause_record_<run_id>.jsonl` with each death (cause, killer), meal (what was eaten), refused eat or loot (reason), hunger samples, starving-line crossings with `food_known` against `food_true`, and a header and footer of counts. State hash equal with the record on and off.

Evidence (host, executed): H1 q186/q187 hashes equal on two worlds; H3 q188 7200 ticks, footer all-zero drops/errors/unknowns; H2 q200 vs main d78934927 overall median 1.0103 (bar 1.03); head-vs-base q199 (23 red-at-both on main, pre-existing; head-only red fixed); H4 q210 PASS (bad=0; 1192#7912135893). q184/q185/q189 used a wrong base (my merge commit 3d3ca9135) and are history only. Reviews: fresh-eyes 1192#7908456865 (no blocking; all fixed), testing-planner 1192#7908391018 (NEEDS_CHANGES, fixed) then OK 1192#7911266624. CI green at 6414dd9f4 (28 pass). Host kits q211 and q214 are queued evidence for the final fixes and do not block.

Known limits: observer only, mode OFF only; a meal's food is the take rule on the prior state, not a measured transfer; duckdb OOM seen only when accumulated under a 5G cap (the cause of that cap behaviour is not measured); the 23 red-at-both tests are the kit archive having no `.git` and four perf timeouts, not this change. Follow-up option: an import-linter `forbidden` contract as a second home for the C4 rule.

The host_run.py paths above point at stored_artifacts because the staging folder was moved at close; the runs used the same file from the staging path.
