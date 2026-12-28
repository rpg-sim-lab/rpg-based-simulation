---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261228-THE-MILESTONE-BLOCK-JUDGES-THREE-RUNS-WITH-DIFFERENT-SEEDS
artifact_type: plan
date: 2026-12-28
tags: [testing, observability]
---

# Plan

One rule decides everything: "before" and "after" are one file each, written by one command from three summaries, and the target is judged on the "after" file only.

1. `tools/test_architecture/daily_report_growth.py`, the command. A batch summary already holds `run_id`, `sha`, `seeds` and, per cell, `world` and `seed`, so nothing is typed by hand:
   `python3 -m tools.test_architecture.daily_report_growth --run <summary.json> --run <summary.json> --run <summary.json> [--same-seeds-as <before file>] --out <file>`.
   - It replaces `--before RUN DATE SUMMARY`. The date is dropped.
   - The file: `{"commit": sha, "worlds": [sorted names], "runs": [{"run", "seeds": [sorted], "growth"} x 3]}`, runs sorted by seeds. The runs hold their totals only, never an average.
   - It writes nothing, prints one line and returns 2 for: another count than three; a run given twice; different commits; a seed in more than one run; different worlds; a run that does not have exactly one cell for each of its worlds and seeds; a run without the numbers for all of its cells (`batch_growth` returns `None`); different limits; a summary that cannot be read or lacks one of these fields.
   - With `--same-seeds-as`: also when that file cannot be read, when the seeds, worlds or limits are not the same as in it, or when the commit is the same.
2. Reading: `read_before` becomes `read_runs(path) -> Optional[RunSet]` for both files. `RunSet` is a frozen dataclass: `commit: str`, `worlds: List[str]`, `runs: List[Block]`. `None` when the file is missing, broken or does not hold three whole runs. `BEFORE` stays; `AFTER` is `creature_milestone_after.json` in the same folder. Neither file exists yet: testing-planner writes the "before" file at the close.
3. `lines(days, before, after, target_percent, label_of)`:
   - Columns: `Before, seeds 42 43` x 3, `After, seeds 42 43` x 3, then the days. With an "after" file only today is shown, without one the three days as now. Today stays bold and last. A run of today started by hand keeps its mark.
   - Limits: from today, else the newest day that has them, else "after", else "before". A side with other limits is a dash, as now.
   - Under the heads, when there is a file, one line per file: `Before: commit <first 9>, runs <id>, <id>, <id>.` and the same for `After`.
   - The target line counts the "after" runs only, for all kinds together and on exact counts, as `_target_line` does now:
     - `Target (10 in 100 in each of the three runs after the last change): not measured yet.` without the file;
     - `... reached.`; `... not reached: 2 of 3 runs are at 10 or more.`;
     - `... cannot be said: the runs after the last change used other limits.` when a side is a dash.
   - No daily run ever counts for it; remove the text about daily runs in a row, also in comments and docstrings.
4. `daily_report_sections.py`: pass `read_runs(BEFORE)` and `read_runs(AFTER)`.
5. `docs/testing/nightly_batch_runbook.md`, section on this block: what "before" and "after" are (one commit each, the same three pairs of seeds, started by hand with `batch` off, one after the other), the command for both, the target line, and that the days are a trend only. Say that the summary is in the artifact `nightly-batch-other` (or in the batch's own artifact for a scheduled run) and is kept 30 days.
6. Ticket: Implementation Notes and Files Changed.

Built (step 3): the lines naming commit and runs stand under the section head, above the first table, because a table has no place for a line under its column heads.

Not to do: a change to `growth_of`, `batch_growth`, `daily_runs` or the workflow; an average; brother pairs; starting a run.
