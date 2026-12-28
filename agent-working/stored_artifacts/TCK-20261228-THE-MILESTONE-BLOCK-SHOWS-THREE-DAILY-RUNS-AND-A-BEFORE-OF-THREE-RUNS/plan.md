---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261228-THE-MILESTONE-BLOCK-SHOWS-THREE-DAILY-RUNS-AND-A-BEFORE-OF-THREE-RUNS
artifact_type: plan
date: 2026-12-28
tags: [testing, observability]
---

# Plan

One rule decides everything: a column is one calendar day of the report, with the scheduled batch of that day or a dash.

1. `nightly_batch/daily_report_activity.yaml`, block `growth`: add `target_percent: 10`. `nightly_batch_activity.Growth` gets the field. It is not written into the run's `growth` block and is not one of the limits.
2. `daily_report_growth.py`:
   - `batch_growth(summary) -> Optional[Block]`: all runs of one batch added together, raw kind names. `None` when there are no runs, a run lacks the numbers or limits differ. `main` uses it too.
   - `DailyRun` (frozen dataclass): `day: str`, `run: Optional[int]`, `scheduled: bool`, `growth: Optional[Block]`.
   - `lines(days, before, target_percent, label_of)`: `days` holds three `DailyRun`, oldest first, today last. Both tables have the columns: one per "before" run (`Before 1 (run N)` to `Before 3`, only with a file), then one per day (the date; today's in bold as now). Limits come from today, else the newest day that has them, else the "before". A side with other limits is a dash, as now. Row order and `All kinds` stay as they are.
   - Under the pairs table one line, for all kinds together, on exact counts and not on the rounded percent (`100 * apart >= target * pairs`, pairs above 0):
     - `Target (10 in 100 on three daily runs in a row): reached.`
     - `... not reached: 1 of 3 runs is at 10 or more.` when all three are readable;
     - `... cannot be said yet: 2 of 3 daily runs have the numbers.` otherwise. A hand-started run of today counts as not there for this line; its column is still shown, with `(started by hand)` in the head.
   - `GOAL`: drop the sentence about the goal, keep the two about chance and about dead creatures.
3. The "before" file: `{"runs": [{"run", "date", "cells", "growth"} x 3]}`, oldest first. `read_before` returns the list, or `None` unless there are exactly three whole entries. `main` takes `--before RUN DATE SUMMARY` three times (`nargs=3`, `action="append"`) and `--out`; it writes nothing and returns 2 for another count than three, a repeated run, a batch without the numbers, or different limits. Sort by date.
4. `daily_report_post.Gh`: `day_and_event(run_id) -> Tuple[str, str]`; `day` uses it.
5. `daily_report_gather.py`: `daily_runs(github, client, summary, day) -> Tuple[List[DailyRun], List[str]]`: today, and the two calendar days before it. Walk `batch_run_ids` below today's run, newest first; ask `day_and_event`; skip a run that is not scheduled; stop at the first run older than two days before. Two scheduled runs on one day: the newest. A failed lookup leaves the day without a run and adds one problem line, as `reference_for` does; it never stops the report. `main` calls it; `build` and `render` pass the list on as `growth_days`; `sections.glance_section` prints it. Without the list (other callers), today's batch is the last column and the two others are dashes.
6. Runbook section "Creatures of one kind grow apart": the three days, the target line, the "before" of three and its command.
7. Ticket: Implementation Notes and Files Changed.

Not to do: storing counts in the posted comment, an average over runs, any change of `growth_of`.

## Changed while building

- `DailyRun.scheduled` is `Optional[bool]`: `None` when today's event could not be looked up. The run then does not count for the target and is not marked as started by hand.
- A failed `day_and_event` lookup ends the walk (one problem line): the day of that run is unknown, so an older run could be taken for the day it belongs to.
- `tests/unit/tools/test_nightly_batch_growth.py`: one `Growth(...)` call gets `target_percent`, because the field has no default.
