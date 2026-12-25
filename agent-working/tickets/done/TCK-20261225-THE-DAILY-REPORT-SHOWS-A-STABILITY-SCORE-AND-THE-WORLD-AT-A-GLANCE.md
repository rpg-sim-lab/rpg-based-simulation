---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261225-THE-DAILY-REPORT-SHOWS-A-STABILITY-SCORE-AND-THE-WORLD-AT-A-GLANCE
phase: done
date: 2026-12-25
tags: [testing]
---

# TCK-20261225-THE-DAILY-REPORT-SHOWS-A-STABILITY-SCORE-AND-THE-WORLD-AT-A-GLANCE

## Title
The daily report on issue 1355 has the accepted format: what changed, the stability score, the world at a glance, the history and the trust section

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
files 7; src none; layers 1

## Request Summary
Source: owner decisions #1093 8059060089, 8059404168, 8059994775 and 8060659718 (the format is accepted as drafted), sent by lead-planner-u24. Status: open.

The target is the draft on issue 1355 (comment 8056156713; copy: `/mnt/data2/tmp-u24/tp-daily-glance/draft_format_FINAL.md`). Build that text and add no section and no score.

## Scope
1. The script writes the draft's five sections in its order: What changed (one table, details folded), World stability score, World at a glance (folded), History, Can you trust this run. "What it says" is written from the numbers, by a fixed rule.
2. Life, per world, both runs added together, each part 0 to 100 and never over 100: creatures left, newcomers per 100 deaths, kinds left, townspeople left, each against the start. Newcomers are all bodies that appear after tick 1. A world with no townspeople at the start leaves that part out. A world with no death has 100 for replacement.
3. A world's score is the average of its halves. The score at the top is the average of the worlds that both days have.
4. Land and towns comes from a block named `land_towns` in each cell: `{"resources": 0-100, "livable_land": 0-100, "working_buildings": 0-100}`, or `{"not_read": reason}`. No block, or `not_read`, shows "–", and the total is Life only. The other ticket writes the block; this one must work without it and with it. On the first day that has it, and on any day when one of the two days lacks it, the report says that the total jumped for that reason.
5. Weights, colour limits and the kind groups of the glance tables (for example "small plant eaters") are in one data file beside the batch config, not in the code.
6. "Last" needs the earlier batch's cause records: read them from that run's artifacts (kept 14 days). If they are gone, "last" shows "–" and the report says so.
7. The history gets one row per batch. The report's own key numbers carry total, Life, Land and towns and the three death counts, so a row outlives the artifacts. The rows for 12-24 and 12-25 are computed by the new script from the two saved batches and kept in a small file.
8. What works today keeps working on the new layout: the owner's replies ("1 watch"), the ticket reply, hidden items, explanations written into an item, days without a report, watch lines, outage texts, the comment size limit, and reading old-format reports.
9. Sentences on what is hard to undo must be true. Checked against the code by testing-planner on 2026-12-25: nothing lowers a region's danger; a closed building reopens when it or its owner can pay the upkeep, and a wrecked one never does. So the draft's words "only if somebody does its upkeep" become "only when its upkeep can be paid". Before you print them, check "too few left no longer find mates", "a kind that died out does not come back by itself" (undead rise from corpses; camps add no bodies) and "an empty town is not settled again by itself"; soften what is not true for every kind, and tell testing-planner which.

## Out of Scope
- Any change in src/, data/ or config/.
- Measuring land and towns (TCK-20261225-THE-DAILY-BATCH-MEASURES-WHAT-THE-LAND-AND-THE-TOWNS-HAVE-LEFT) and time per goal, distance and goals per creature (TCK-20261225-THE-DAILY-REPORT-SHOWS-WHAT-CREATURES-SPEND-THEIR-TIME-ON).
- New sections, scores, signs or states. Improvements come later, from use.

## Acceptance Criteria
1. From the saved batches 51546643261 and 51674504298 the script gives the draft's numbers: 44 to 49, the 12 world scores, every number in the glance tables. Each number that differs is explained in the ticket; the draft came from one-off scripts that nobody reviewed, so the draft can be the one that is wrong.
2. Tests show: no `land_towns` block, a full block, a `not_read` block, the first day with it, a world without townspeople, a world without deaths, a new world, missing records of the last batch.
3. Tests show that owner replies, ticket replies, hidden items and explanations work on a new-format comment, and that an old-format comment is still read.
4. A missing number never reads 0.
5. The whole report for the two saved batches is in the ticket's stored artifacts, and testing-planner has read it before the PR opens.
6. The runbook describes the score and each section. The diff changes nothing in src/, data/ or config/.
7. testing-planner reads the first automatic report in the new format against the data.

## Related Tickets
- TCK-20261225-THE-DAILY-BATCH-MEASURES-WHAT-THE-LAND-AND-THE-TOWNS-HAVE-LEFT
- TCK-20261225-THE-DAILY-REPORT-SHOWS-WHAT-CREATURES-SPEND-THEIR-TIME-ON
- TCK-20261225-THE-DAILY-BATCH-POSTS-A-PLAIN-REPORT-OF-WHAT-STANDS-OUT-EVERY-DAY
- TCK-20261118-TEMPORAL-SCALE-AUDIT-CAN-THE-CURRENT-CALENDAR-CARRY-MULTI-GENERATION-RUNS

## Related Docs
- `docs/testing/nightly_batch_runbook.md`
- `docs/observability/cause_record.md`

## Related Stored Artifacts
- `agent-working/stored_artifacts/TCK-20261225-THE-DAILY-REPORT-SHOWS-A-STABILITY-SCORE-AND-THE-WORLD-AT-A-GLANCE/` (investigation, plan, test plan, the report for the saved batches)

## Related Code Areas
- `tools/test_architecture/daily_report_text.py`
- `tools/test_architecture/daily_report_gather.py`
- `tools/test_architecture/daily_report_post.py`
- `tools/test_architecture/daily_report_pick.py`
- `tests/unit/tools/test_daily_report.py`

## Assumptions / Open Questions
- The one-off scripts behind the draft are in `/mnt/data2/tmp-u24/daily-format/` (`score.py`, `glance.py`). Use them to see how a number was counted; do not copy them in.
- The posting code finds an item by its heading line. The new table has no such heading, so that part changes.

## Durable state, lifecycle and clocks
No game state. The history lives in the report comments and in one small file for the first two days.

## Problem
The report says what stood out, but not whether a world can go on, and it shows no steady numbers to compare from day to day.

## Approach
Compute the score and the tables from the cause records and the summary that the batch already keeps, and render the accepted text.

## Revert Path
Revert the commit: the old report is written again, and old-format reports are still read.

## Implementation Notes
- Rulings of testing-planner taken: a land record missing in one or two worlds leaves them out of both days' total (the limit is in the settings
  file), in more than two the day is Life only; a note under the part rows; a line when the last score reads differently from its own report; the
  run duration from GitHub's run times, left out when unreadable; cause details such as "15 of 32" are not computed. A world left out for a land
  record shows its Life half on both days.
- New: `daily_report_sections.py`; `daily_report_history.json` (rows of 12-24 and 12-25). No workflow change: the report job downloads the earlier
  run's cause records with `gh run download`, under the permissions it already has. `yaml` is imported inside `load_settings`, because the posting
  job runs the system python with nothing installed and its module now reaches the score module.

AC1, the report for the saved batches against the draft: the score, the 12 world scores, the glance numbers and the history rows are equal. What
differs: the draft's explanations written by hand (the item paragraphs, "probably since #1304 ...", the "Check next time" line on
`highland_traverse`) are not written by the script, which prints its own facts per item; "Your answer" shows the reply words where no answer is
logged; the hungry kinds are named highest share first (spiders, orcs, wolves); "never ate" also lists lizardfolk (1 of 16); the softened wording;
the added note under the part rows; "Recorded since #1359, not in this report yet" (the draft's "from the next run" would be wrong from the second
day); "One row per batch, over the runs it shares with the batch before it"; "22 of 24 runs exist in both" added; no duration (the saved batches
hold no run times); the folded key numbers at the end.

First CI run of #1377: 35 report tests failed on `KeyError: 'day1_deaths'`, a town row without the count stopped the whole report, against
criterion 4. `_town_sum` now gives no number (a dash) when a town row lacks the name; one test added.

## Test Summary
The tests are shown by CI on the PR (`tests/unit/tools`, `tests/static`); no result here. Local ruff and mypy ran outside the host queue and
are not counted. A subagent also ran the new test file's functions once from a stubbed driver (no `src` import, no pytest); not counted either.
A queued run of the report tests with ruff and mypy on the report files follows when the host has a gap.

## Files Changed
- `tools/test_architecture/daily_report_{score,sections,text,post,gather}.py`
- `tools/test_architecture/nightly_batch/daily_report_score.yaml`, `daily_report_history.json`
- `tests/unit/tools/test_daily_report.py`, `tests/unit/tools/test_daily_report_score.py`
- `docs/testing/nightly_batch_runbook.md`

## Completion Summary
The daily report is written in the accepted format with the stability score. Acceptance criteria:
1. Shown in `report_for_saved_batches.md`; differences listed under Implementation Notes. Read by testing-planner.
2. `tests/unit/tools/test_daily_report_score.py`; result from CI on the PR.
3. The same file and `test_daily_report.py`; result from CI on the PR.
4. `test_a_missing_number_never_reads_zero` and the dash cases in the same file; result from CI on the PR.
5. `report_for_saved_batches.md` in stored artifacts, read by testing-planner before the PR.
6. `docs/testing/nightly_batch_runbook.md`; the diff has nothing in `src/`, `data/` or `config/`.
7. Open: testing-planner reads the first automatic report in the new format.
The earlier-batch record download and the run times run only on GitHub and have not been executed yet.
