---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20270101-THE-DAILY-REPORT-LISTS-CREATURES-THAT-STAND-ON-ONE-TILE-FOR-LONG
artifact_type: plan
date: 2027-01-01
tags: [testing]
---

# Plan

One worker run. No change under `src/`, no change of a check, an alarm or the stability score.

1. `tools/test_architecture/nightly_batch/daily_report_activity.yaml`: block `stands:` with `longer_than: 1000` (ticks), `rest_row: Rest and heal` and `rows_shown: 10`, one comment per key as in the blocks above it. `nightly_batch_activity.py`: a frozen dataclass `Stands` with these, read in `load_settings` like `Power`.
2. New `tools/test_architecture/nightly_batch_stand.py`, no `src` import, modelled on `nightly_batch_town.py`: class `StandSum(longer_than, rest_goals, is_night)`.
   - `tick(tick, bodies)` with `(body id, species, goal name, fields)` of every living body: opens, continues or closes stands. A followed body that is missing from the call is closed.
   - `hit(body)` closes its stand. In the record the marks of a tick come after its body rows, and the tick or key row comes last; write the feed so that a hit on tick t closes the stand before tick t is counted, and a new one may open on tick t.
   - `summary()` closes what is open and gives `{"longer_than": n, "groups": [[goal, species, stands, mostly at night, longest, first tick, body], ...]}`, sorted by goal and species. "Mostly at night" is more than half of its ticks. Of two equally long the earlier first tick, then the lower body id. Calling it twice gives the same.
   - The goal name comes from `goal_name` of the activity module (pass the finished name in, so the modules do not import each other). On a tie the goal held first.
3. `Activity`: new optional argument `is_night`, default `None`; with `None` the summary has no `stands` key, as `town` without a bed price. Feed it in `_tick` beside the town sum, and the `fight` marks from tick 1 on.
4. `nightly_batch_record._new_sum`: import `is_night` from `src.core.calendar` inside the function in its own try, like the bed price; a failure there loses only this block.
5. New `tools/test_architecture/daily_report_stand.py`, no `src` import and no yaml: `lines(cells, label_of, rows_shown)` takes the cells with their `(world, seed)` keys. Title `### Who stands still for long?`. One sentence: "N creatures held a goal and stayed on one tile for more than 1,000 ticks (10 hours)." The hours are worked out from the run's `ticks_per_day`. Table: Goal | Kind | Stands | Mostly at night | Longest (ticks) | Where the longest is ("world, seed 43, body 33, from tick 5,574"). Runs are added together by goal and shown kind; most stands first, then the longest, then names. Underscores are shown as blanks. Above `rows_shown` rows, one line says how many rows and stands are not shown.
   Foot, small: "Not counted: creatures without a goal, resting, in a bed, or in a fight. A search for food pauses at night on purpose. The record does not show whether a creature works or eats where it stands."
   No run with the block: "Not measured: no run has these numbers." Some runs without it: the sentence of `daily_report_power` with the count. No stand at all: the sentence with 0 and no table.
6. `daily_report_sections.glance_section`: its lines right after the power part.
7. `docs/testing/nightly_batch_runbook.md`: one short paragraph beside the other parts of section 3.

Changed in the build: the sentence of step 5 reads "N times a creature held a goal and stayed on one tile for more than 1,000 ticks (10 hours)." N is the number of stands, and one creature can have several, so "N creatures" would be wrong.

Watch: `daily_report_sections.py` and `nightly_batch_activity.py` are near no limit, but the complexity check holds `_tick` and `feed` low; put the logic into the new module. The posting job imports the report modules with the standard library alone.

Added by testing-planner after the build, on rpg-designer's wish: the column "Lost health", stands in which health fell between two of their ticks. It parts a harmless wait from a starving one.
