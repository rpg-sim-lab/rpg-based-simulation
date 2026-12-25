---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261225-THE-DAILY-BATCH-MEASURES-WHAT-THE-LAND-AND-THE-TOWNS-HAVE-LEFT
phase: done
date: 2026-12-25
tags: [testing]
---

# TCK-20261225-THE-DAILY-BATCH-MEASURES-WHAT-THE-LAND-AND-THE-TOWNS-HAVE-LEFT

## Title
The daily batch measures per run what is left of the resources, the livable land and the working buildings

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
files 5; src none; layers 1

## Request Summary
Source: owner decisions #1093 8059060089, 8059404168, 8059994775 and 8060659718 (the format is accepted as drafted), sent by lead-planner-u24. Status: open.

This gives the second half of the stability score, "Land and towns". The measuring rules are testing-planner's and lead-planner-u24 agreed with them on 2026-12-25.

## Scope
Each cell gets a block `land_towns` with three numbers from 0 to 100 against the start of the run, never over 100, plus the counts behind them.
1. Resources: how full the places are on average over the last day of the run, as a share of the start. Food places and material places apart; the lower of the two counts. Places refill by themselves, so charges left plus regrowth would read 100 nearly always, and one count at the end punishes a patch that is about to refill. Read once every 200 ticks of the last day. Places that appear during the run count.
2. Livable land: the share of the land, by area, whose danger has not grown since the start by more than a smallest change. Danger grows in steps of 0.01 and nothing lowers it. Start with 0.1.
3. Working buildings: buildings that work, as a share of the buildings that worked at the start. A building counts as lost only if it was closed at every reading of the last day, or is gone or wrecked.
4. Source: the world compiled again for the start, and the replay's changes carried forward, as the check for repeated moves already does. The values carried to the last tick must equal the run's final state. If they do not, or the replay has missing ticks, the block is `{"not_read": reason}`.
5. The smallest change, the reading interval and the length of the last stretch are in the batch's data file.

## Out of Scope
- Any change in src/, data/ or config/.
- `rpg_gate_run.py`, `rpg_gate_harness.py` and `kernel_pinning.py`: they are part of the hash that every saved gate baseline carries, so an edit makes all of them count as outdated. If the replay cannot give a value, stop and tell testing-planner.
- Money, prices, weather and region ownership.
- The report text (TCK-20261225-THE-DAILY-REPORT-SHOWS-A-STABILITY-SCORE-AND-THE-WORLD-AT-A-GLANCE).

## Acceptance Criteria
1. A short real-kernel run gives the block, and its last values equal the final state. A control in which one change of each sort is left out gives `not_read`.
2. Tests with built data: a place emptied that refills, a place that never refills, only food falling, danger grown by less and by more than the smallest change, a building closed for part of the last day, closed all day, and wrecked.
3. Data that cannot be read says `not_read` with a reason, never 0 or 100. The cell's other numbers stay.
4. The added time per cell is measured on one real cell and written in the ticket. Over 60 seconds: tell testing-planner before the PR.
5. The final state hash of a cell is the same as before the change.
6. The first batch on main gives the block for all 24 cells (testing-planner reads it, with the spread of the danger changes, to judge the 0.1).
7. The diff changes nothing in src/, data/ or config/. The runbook names the three numbers.

## Related Tickets
- TCK-20261225-THE-DAILY-REPORT-SHOWS-A-STABILITY-SCORE-AND-THE-WORLD-AT-A-GLANCE
- TCK-20261224-THE-GATE-REPORT-AND-THE-DAILY-BATCH-READ-THE-MISSING-TICKS-OF-A-REPLAY
- TCK-20261225-THE-DAILY-BATCH-KEEPS-THE-REVIEW-RECORD-OF-ITS-RUNS

## Related Docs
- `docs/testing/nightly_batch_runbook.md`
- `docs/mechanics/05_world_evolution.md`

## Related Stored Artifacts
None yet.

## Related Code Areas
- `tools/test_architecture/nightly_batch_repeat.py`
- `tools/test_architecture/nightly_batch_metrics.py`
- `tools/rpg_measure/replay_reader.py`
- `tests/unit/tools/test_nightly_batch_metrics.py`

## Assumptions / Open Questions
- That the replay holds every change of a place, a region and a building comes from reading the code. Check it first.
- Food places are those whose yield can be eaten; use the content's own rule, no list of names.
- Both this and the repeated-moves check read the whole replay: read it once if that is simple.

## Durable state, lifecycle and clocks
None. The numbers are computed after a run, from its records.

## Problem
A world whose creatures live on can still be running out of food, safe land or working buildings, and no daily number shows it.

## Approach
Carry the replay forward from the compiled start world and compare its last day with the start.

## Revert Path
Revert the commit. The report shows "–" for Land and towns again.

## Implementation Notes
- New module `nightly_batch_land_towns.py`; the cell gets `land_towns` with `resources`, `livable_land`, `working_buildings` and `counts`.
- Step 1 on the real kernel: the values carried from the replay equal the live state on every tick (building health changed in neither check run and is
  covered with built data).
- "Danger" is the region's hazard level. The last-tick comparison catches a stream that is missing or wrong at the end, not every missed change.
- Measured on `crowded_frontier` seed 42, 7200 ticks (run 727 s): the block adds 23.6 s and leaves the final state hash unchanged. The longest
  per-world job of the last batch was 1274 s, far under the 3000 s per cell.
- The block of that cell: resources 67.2 (food places 67.2, material places 100.0, 12 readings), livable land 100.0 (7 regions, none more
  dangerous), working buildings 100.0 (6 of 6).
- At the start of the run every batch world, both seeds, has a working building and a place. `urban_political` and `resource_dense_basin` have no food
  place, so their `resources` counts material places only. No world lacks one of the three numbers.
- Carried with this PR: the daily report's "Generations" bullet now names the 2026-12-25 decision that bodies age in days. It must change again when
  TCK-20261225-LIFE-STAGES-ARE-DECLARED-PER-SPECIES-AND-FOUNDERS-START-AT-SPREAD-AGES is merged.

## Test Summary
- The nightly batch and daily report test files under `tests/unit/tools/`: 219 passed on the branch with main merged (9d87aa34b); later commits change report text and records only.
- mypy and the code-health gate read `src/` only, which this change does not touch.

## Files Changed
- `tools/test_architecture/nightly_batch_land_towns.py` (new), `nightly_batch_metrics.py`, `nightly_batch/config.yaml`,
  `daily_report_sections.py` (the "Land and towns" and "Generations" bullets)
- `tests/unit/tools/test_nightly_batch_land_towns.py` (new), `test_nightly_batch_metrics.py`
- `docs/testing/nightly_batch_runbook.md`

## Completion Summary
The daily batch now says per cell what is left of the resources, the livable land and the working buildings. Acceptance criterion 6 (all 24 cells on
the first batch on main) is read by testing-planner after the merge.
