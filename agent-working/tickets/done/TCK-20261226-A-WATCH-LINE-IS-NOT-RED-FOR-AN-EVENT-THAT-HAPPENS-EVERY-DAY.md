---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261226-A-WATCH-LINE-IS-NOT-RED-FOR-AN-EVENT-THAT-HAPPENS-EVERY-DAY
phase: done
date: 2026-12-26
tags: [testing]
---

# TCK-20261226-A-WATCH-LINE-IS-NOT-RED-FOR-AN-EVENT-THAT-HAPPENS-EVERY-DAY

## Title
A watch line is not red for an event that happens every day

## Status
DONE

## Tier
standard

## Type
repair

## Priority
P1

## Route
R1

## Estimate
files 6; src none; layers 1

## Request Summary
Source: testing-planner read the first daily report in the new format on 2026-12-25; rpg-planner asked for the wording. Status: open.

The report on issue 1355 for batch 51853933233 said that #1345 "went wrong". Its watch line ends in `wrong=combat_damage`, and every ordinary hit writes that event (27 in one run). The owner was asked to answer a false alarm.

## Scope
1. The event after `wrong=` counts as wrong only if the last good batch, which ran without this change, did not have it either. If that batch has the event, the line reads "cannot be judged by this event" and is listed for reading by hand, never red.
2. Without a last good batch, or when its counts cannot be read, the same: read by hand, with the reason.
3. The daily report gives such a line no red item and asks for no answer.
4. `delivery_process.md`, beside the format of the line: the event after `wrong=` must be one that should never happen; otherwise leave the bracket out. The same sentence in the runbook.
5. The runbook's second example uses `wrong=record:refusal`, which ordinary runs have too: replace it.
6. The History table of the daily report shows two rows with the date 12-25: show what tells them apart, for example the run's time.

## Out of Scope
- Any change in src/, data/ or config/.
- New sorts of watch lines, or a new section in the daily report (#1093 8060659718).

## Acceptance Criteria
1. Tests with built batches: the event is new (red), it was in the last good batch too (not red, read by hand), there is no last good batch, and its counts cannot be read.
2. The saved data of batch 51853933233 with 51674504298 as the last good batch: the line of #1345 is not red (it reads "cannot be judged": that older batch holds
   no event counts, so they cannot be read), and the lines of #1357, #1370 and #1378 read as before.
3. A line with an event that should never happen (`InvariantViolation`) still turns red when it is planted.
4. Two batches of one date can be told apart in the History table.
5. The guide and the runbook carry the sentence, and no example uses an everyday event.

## Related Tickets
- TCK-20261225-THE-DAILY-BATCH-POSTS-A-PLAIN-REPORT-OF-WHAT-STANDS-OUT-EVERY-DAY
- TCK-20261225-THE-DAILY-REPORT-SHOWS-A-STABILITY-SCORE-AND-THE-WORLD-AT-A-GLANCE

## Related Docs
- `docs/guides/delivery_process.md`
- `docs/testing/nightly_batch_runbook.md`

## Related Stored Artifacts
- `agent-working/stored_artifacts/TCK-20261226-A-WATCH-LINE-IS-NOT-RED-FOR-AN-EVENT-THAT-HAPPENS-EVERY-DAY/`

## Related Code Areas
- `tools/test_architecture/nightly_batch_watch.py`
- `tools/test_architecture/daily_report_pick.py`
- `tools/test_architecture/daily_report_sections.py`
- `tests/unit/tools/test_nightly_batch_watch.py`

## Assumptions / Open Questions
- A line may name an event that was already wrong before the change. Then it reads "by hand", which is right: the batch cannot say that this change caused it.
- `delivery_process.md` is a governing document: give agent-working-planner-u24 the sentence before the PR.

## Durable state, lifecycle and clocks
None. The numbers are computed after a run, from its records.

## Problem
`tools/test_architecture/nightly_batch_watch.py:105`: a line was judged from this batch alone. The report asks the owner about a fault that does not exist, because an everyday event was named as the sign of a fault.

## Approach
Compare the event with the last good batch before a line may turn red, and say in the guide which events fit.

## Revert Path
Revert the commit. Watch lines are judged as before.

## Implementation Notes
`unjudged` in `nightly_batch_watch.py` holds a line back when this batch has the `wrong` name and the last good batch has it too, is missing or cannot be
read. The History table adds the run id to rows that share a date. agent-working-planner-u24 was sent the guide sentence.

## Test Summary
q796 on 0554bdc8 (report, nightly-batch, doc-reader tests): 977 passed, 2 failed, both wrong expectations in new tests; corrected afterwards, not rerun on the
host (testing-planner): the PR's CI is their first green run. The real-kernel test of the second count passed in that run.

## Files Changed
- `tools/test_architecture/nightly_batch_watch.py`, `nightly_batch_runs.py`, `daily_report_sections.py`.
- `tests/unit/tools/test_nightly_batch_watch.py`, `test_daily_report_score.py`, `tests/fixtures/watch_lines/`.
- `docs/guides/delivery_process.md`, `docs/testing/nightly_batch_runbook.md`.

## Completion Summary
A watch line turns red only for an event the last good batch did not have. testing-planner reads the first report.
