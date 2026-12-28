---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261228-THE-MILESTONE-BLOCK-JUDGES-THREE-RUNS-WITH-DIFFERENT-SEEDS
phase: done
date: 2026-12-28
tags: [testing, observability]
---

# TCK-20261228-THE-MILESTONE-BLOCK-JUDGES-THREE-RUNS-WITH-DIFFERENT-SEEDS

## Title
The milestone block judges the target on three runs with different seeds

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
files 5; src 0; layers 1

## Request Summary
Source: owner decision #1093 8154846676 (2026-12-28), sent by lead-planner-u24. Status: starts when the CI split (TCK-20261228-THE-MECHANIC-SCENARIOS-RUN-IN-THEIR-OWN-TWO-CI-JOBS) is on main; needed before the milestone's change 2a merges.
Every daily run uses the same two seeds and is skipped on unchanged code, so three daily runs in a row say little about chance and may never come. "Before" and "after" are now one commit each, run with the same three seed pairs. The target, 10 in 100 pairs in all three runs, stays.

## Scope
1. The "before" file also holds the commit and the seeds of each run. The writing command refuses runs of different commits and runs that share a seed. Runs started by hand are accepted.
2. A second file, "after", is written by the same command. It is refused unless its seed pairs are those of the "before".
3. The block shows the three "before" runs and the three "after" runs, each under its seeds and with its own numbers, never an average.
4. The target line is judged on the three "after" runs. Without them it says that they are not measured yet.
5. The daily runs stay visible as a trend and no longer count for the target. With an "after" file only today's run is shown beside it, so that the table stays readable.

## Out of Scope
- Starting the runs; rpg-planner names the commit and the seed pairs.
- The target, the limits and the worlds.

## Acceptance Criteria
1. Three "after" runs at or over the target say reached; two of three say not reached, with the count.
2. Mixed commits, a shared seed, other limits, a run without the numbers, or "after" seeds that differ from "before" write nothing and return an error.
3. A real hand-started run with other seeds is read by the command.
4. A daily run never changes the target line.
5. The posted comment stays inside its size limit.

## Related Tickets
- TCK-20261228-THE-MILESTONE-BLOCK-SHOWS-THREE-DAILY-RUNS-AND-A-BEFORE-OF-THREE-RUNS (done)
- TCK-20261228-CREATURES-GROW-AND-FIGHT-IN-THEIR-OWN-WAY-EPIC

## Related Docs
- docs/testing/nightly_batch_runbook.md

## Related Stored Artifacts
None.

## Related Code Areas
- `tools/test_architecture/daily_report_growth.py`

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: no src change

## Problem
The target line waits for three daily runs in a row, which the owner replaced by three seed pairs on one commit.

## Approach
Keep the block and its command, add commit and seeds to the file, and write a second file for "after".

## Revert Path
Revert the commit; the target is judged on daily runs again.

## Implementation Notes
- The command is `--run` three times, with `--same-seeds-as` for "after". `read_runs` returns a `RunSet` and reads both files. The date of a run is dropped.
- The lines naming commit and runs stand under the section head, above the first table (a table has no place for a line under its column heads).
- The page test in `test_daily_report.py` points `BEFORE` and `AFTER` at absent files, so it does not change once the files are committed.
- `creature_milestone_before.json` holds the runs 52325847651, 52330575449 and 52334804049, all on 7b9e9965e, seeds 42 43, 44 45 and 46 47.

## Test Summary
testing-planner, by hand on real runs: the command wrote the "before" file from three runs started by hand with the seeds 42 43, 44 45 and 46 47; it refused a run given twice and a run of another commit, and wrote nothing. A real report page has 14,748 characters with "before" and 15,709 with a trial "after", limit 65,536.
The queued host check (q1016) did not run: a game measurement had the host. The unit tests and the type check run in the PR's own checks; none of them had run before the first push.

## Files Changed
- `tools/test_architecture/daily_report_growth.py`
- `tools/test_architecture/daily_report_sections.py`
- `tools/test_architecture/nightly_batch/daily_report_activity.yaml` (comment only)
- `tests/unit/tools/test_daily_report_growth.py`
- `tests/unit/tools/test_daily_report.py`
- `docs/testing/nightly_batch_runbook.md`
- `tools/test_architecture/nightly_batch/creature_milestone_before.json` (new)

## Completion Summary
The target line is judged on three "after" runs of one commit with the same three pairs of seeds as "before"; the daily runs are a trend only. "Before" on 7b9e9965e: 16 of 426, 14 of 462 and 18 of 489 pairs apart. Built by worker run r20261228164219-e087e8 (11 min, 0.69 USD).
Left: the "after" file, written when rpg-planner names the commit with the milestone's last change.
