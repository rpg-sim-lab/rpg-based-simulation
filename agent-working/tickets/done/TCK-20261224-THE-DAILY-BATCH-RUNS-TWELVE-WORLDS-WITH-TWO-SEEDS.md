---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261224-THE-DAILY-BATCH-RUNS-TWELVE-WORLDS-WITH-TWO-SEEDS
phase: done
date: 2026-12-24
tags: [testing]
---

# TCK-20261224-THE-DAILY-BATCH-RUNS-TWELVE-WORLDS-WITH-TWO-SEEDS

## Title
The daily batch runs about twelve normal worlds with two seeds, and lists deaths instead of raising alarms on them

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R1

## Estimate
files 9; src none; layers 1

## Request Summary
Source: owner decision #1093 8024911069 (2026-12-24), which names testing-planner for this change; worlds, rules and limits from rpg-planner, 2026-12-24. Status: open.

The batch runs 3 worlds x 8 seeds. The owner wants more worlds and fewer seeds: 24 runs of 7,200 ticks, once a day on main. Deaths and extinctions are listed daily and reviewed once per milestone; they no longer raise an alarm.

## Scope
1. Worlds (names as in `nightly_batch/config.yaml`): frontier_living_world, crowded_frontier, urban_political, frontier_extended, frontier_marches, generated_frontier_3_42, lifecycle_full_coverage_world, swamp_border_world, sandbox_world, resource_dense_basin, highland_traverse, wilderness_survival. Spare: hero_guild_routing. Seeds 42 and 43.
2. A trial dispatch first: the nine new worlds have never been through `nightly_batch_metrics`, and their run time and survival at 7,200 ticks are unknown. Today's cells take 250 to 1,055 s; the limit is 3,000 s. A world that does not fit is replaced by the spare after asking rpg-planner.
3. Split the jobs by world, not by seed: `shard_matrix` splits seeds, so 12 x 2 would give 24 one-seed jobs with an idle worker each.
4. Deaths, extinctions and person-days become plain lists for every world. Alarms stay for a crash and for people eating people. (Seed mismatch and hard-law alarms: TCK-20261224-THE-DAILY-BATCH-CHECKS-HASH-SEEDS-REPEATED-MOVES-TICK-TIME-AND-FOUR-HARD-RULES.)
5. Known losses are listed with their ticket, not flagged: crowded_frontier, urban_political, frontier_living_world, highland_traverse (tickets below).
6. Remove what only served the trial: the baseline runs, cleared run ids, the trial figures and the fresh-seed confirmation, if nothing else reads them.
7. Docs: `nightly_batch_runbook.md` (it cites #634 7952322902 and #1093 7952409049), `standard_behaviour_kit.md` lines 14 and 83 and `behaviour_kit/default.yaml` line 18 (they cite 7709730784) state the new rules and cite 8024911069.

## Out of Scope
- The new checks (TCK-20261224-THE-DAILY-BATCH-CHECKS-HASH-SEEDS-REPEATED-MOVES-TICK-TIME-AND-FOUR-HARD-RULES).
- Any change in src/, data/ or config/.
- Balance work on a world that dies out.

## Acceptance Criteria
1. One dispatch on a branch runs all 24 cells, and the ticket lists each world's run time and survivors. No cell passes the 3,000 s limit.
2. The report lists deaths, extinctions and person-days for every world. A test shows that a large rise in deaths raises no alarm, and that a crash and a person eaten by people each still do.
3. A cell that did not run reads "not run", never 0.
4. The job matrix has no job with one seed and an idle worker.
5. No file of the batch or the behaviour kit still cites a rule that 8024911069 replaced as if it were in force.

## Related Tickets
- TCK-20261224-THE-DAILY-BATCH-CHECKS-HASH-SEEDS-REPEATED-MOVES-TICK-TIME-AND-FOUR-HARD-RULES
- TCK-20261224-SLOW-REGRESSION-RUNS-TWICE-A-DAY-AND-THE-RPG-GATE-REPORT-ONLY-BY-HAND
- TCK-20261222-A-NIGHTLY-BATCH-RUN-ON-GITHUB-COMPARES-DEATHS-AND-EXTINCTIONS-FOR-THE-ONE-WEEK-TRIAL
- TCK-20261219-GOBLINS-AND-SMALL-PLANT-EATERS-DIE-OUT-IN-THE-GATE-WORLDS-AT-MAIN
- TCK-20261214-RESTED-ORCS-WIPE-OUT-THE-CROWDED-VILLAGE-IN-DAYLIGHT
- TCK-20261119-A-GENERATED-FRONTIER-WORLD-FALLS-BELOW-ITS-POPULATION-FLOOR-BY-TICK-800

## Related Docs
- `docs/testing/nightly_batch_runbook.md`
- `docs/plans/test_architecture/standard_behaviour_kit.md`

## Related Stored Artifacts
- `agent-working/stored_artifacts/TCK-20261222-A-NIGHTLY-BATCH-RUN-ON-GITHUB-COMPARES-DEATHS-AND-EXTINCTIONS-FOR-THE-ONE-WEEK-TRIAL/`

## Related Code Areas
- `tools/test_architecture/nightly_batch/config.yaml`, `nightly_batch_{compare,metrics,runs}.py`
- `.github/workflows/nightly-batch.yml`
- `tools/test_architecture/behaviour_kit/default.yaml`
- `tests/unit/tools/test_nightly_batch_{compare,metrics,runs}.py`

## Assumptions / Open Questions
- The two largest new worlds are expected to take up to about 1,300 s (rpg-planner, inferred).
- With 2 seeds a statistical test on deaths can hardly fire, which is why it goes.

## Durable state, lifecycle and clocks
N/A: no src change

## Problem
The batch sees three worlds and compares death averages, which no longer decide anything; most worlds are never run for long on main.

## Approach
Change the config and the job split, cut the alarms to the ones the owner kept, prove it with one dispatch, and update the docs in the same PR.

## Revert Path
Revert the PR: the batch goes back to 3 worlds x 8 seeds.

## Implementation Notes
- Alarms are now a failed cell, a person eating from a person's body and a hard-law ERROR. The extinction rule, the deaths and person-days
  t-test and the spread table are removed. Deaths, extinctions and person-days are one table; known losses are listed from the config.
- One job per world holds both seeds. The last good batch must hold the same world and seed cells; the 3-world batches are never compared.
- The behaviour kit's default test marker is `not slow and not extra_slow`; a job config can set `not extra_slow`.
- After run 51546643261, `wilderness_survival` (no people at all) was swapped for `hero_guild_routing` (16 people, 31 bodies, read from its
  resolved world file), agreed by rpg-planner. The 24 cells below are that run's, with the old set. `hero_guild_routing` is not measured yet; the
  larger worlds, with up to 68 bodies, fit the 3,000 s limit. If it does not fit, `wilderness_survival` comes back and is the spare.
- Push of `testing-daily-batch`, PR #1280 and the branch dispatch: decided by testing-planner (plan approval, 2026-12-24).

## Test Summary
CI on PR #1280 at 388c15805: 22 checks passed, 5 skipped. Branch dispatch 51546643261 at the same commit (2026-12-24, 08:34Z to 09:14Z):
24 of 24 cells ran, report green, "nothing to compare with yet". Longest cell 1228 s of the 3000 s limit; longest job 21 minutes.

| world | seed | people's deaths | all deaths | person-days | species with no body left | wall s |
|---|---|---|---|---|---|---|
| crowded_frontier | 42 | 28 | 29 | 57.9 | goblin | 233 |
| crowded_frontier | 43 | 33 | 33 | 57.2 | none | 281 |
| frontier_extended | 42 | 36 | 56 | 35.4 | elf, human, orc, small_plant_eater, wolf | 592 |
| frontier_extended | 43 | 34 | 45 | 48.5 | elf, goblin, orc, small_plant_eater | 977 |
| frontier_living_world | 42 | 32 | 58 | 16.9 | human, small_plant_eater, wolf | 537 |
| frontier_living_world | 43 | 18 | 41 | 47.5 | goblin, small_plant_eater | 1228 |
| frontier_marches | 42 | 42 | 71 | 29.3 | goblin, human, small_plant_eater, spider | 935 |
| frontier_marches | 43 | 33 | 52 | 51.7 | goblin, orc, small_plant_eater | 1081 |
| generated_frontier_3_42 | 42 | 37 | 47 | 23.9 | goblin, orc | 283 |
| generated_frontier_3_42 | 43 | 30 | 36 | 64.9 | orc | 588 |
| highland_traverse | 42 | 13 | 18 | 5.2 | human, wolf | 44 |
| highland_traverse | 43 | 13 | 25 | 5.1 | human, wolf | 67 |
| lifecycle_full_coverage_world | 42 | 17 | 27 | 65.8 | orc, small_plant_eater | 469 |
| lifecycle_full_coverage_world | 43 | 24 | 32 | 37.0 | orc, small_plant_eater | 396 |
| resource_dense_basin | 42 | 3 | 8 | 54.4 | spider | 425 |
| resource_dense_basin | 43 | 12 | 17 | 33.4 | orc | 368 |
| sandbox_world | 42 | 0 | 8 | 40.8 | small_plant_eater | 553 |
| sandbox_world | 43 | 0 | 8 | 39.0 | small_plant_eater | 640 |
| swamp_border_world | 42 | 4 | 14 | 74.5 | small_plant_eater | 1063 |
| swamp_border_world | 43 | 15 | 27 | 49.6 | small_plant_eater | 729 |
| urban_political | 42 | 15 | 15 | 49.1 | none | 221 |
| urban_political | 43 | 8 | 8 | 68.8 | none | 298 |
| wilderness_survival | 42 | 0 | 14 | 0.0 | small_plant_eater | 221 |
| wilderness_survival | 43 | 0 | 10 | 0.0 | small_plant_eater | 190 |

Changed after the dispatch: the known-loss line no longer repeats "no ticket" (report text only); a missing `Tuple` import; the shard jobs run
six at a time (`max-parallel: 6`), so the batch leaves CI slots for pull requests.

## Files Changed
- `.github/workflows/nightly-batch.yml`
- `tools/test_architecture/nightly_batch/config.yaml`, `nightly_batch_compare.py`, `nightly_batch_runs.py`
- `tools/test_architecture/behaviour_kit/config.py`, `default.yaml`, `README.md`
- `tests/unit/tools/test_nightly_batch_compare.py`, `test_nightly_batch_runs.py`
- `docs/testing/nightly_batch_runbook.md`, `docs/plans/test_architecture/standard_behaviour_kit.md`

## Completion Summary
The daily batch runs 12 worlds on seeds 42 and 43, lists deaths and extinctions and alarms only on defects.
