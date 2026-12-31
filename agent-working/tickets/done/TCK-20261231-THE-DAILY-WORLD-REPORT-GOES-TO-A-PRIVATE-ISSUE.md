---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261231-THE-DAILY-WORLD-REPORT-GOES-TO-A-PRIVATE-ISSUE
phase: done
date: 2026-12-31
tags: [testing]
---

# TCK-20261231-THE-DAILY-WORLD-REPORT-GOES-TO-A-PRIVATE-ISSUE

## Title
The daily world report is built and posted by a job on the host, on an issue of a private repository

## Status
DONE

## Tier
standard

## Type
feature

## Priority
P1

## Route
R2

## Estimate
files 9; src 0; layers 1

## Request Summary
Owner decision of 2026-12-31, given to lead-planner-u24 and recorded on the owner's private decisions issue (comment 8248514558): new daily world reports go to an issue of a private repository, now, as a small change; issue #1355 stays as history; the failure reports stay public. Until it works, reports go on to #1355.

## Scope
1. `tools/test_architecture/daily_report_publish.py` (new): finds the finished daily batches of main that have no report yet, builds each report from the batch's artifacts with the code that builds it today, and posts it on the target issue. A run that left no batch gets the short "no report" text, as today.
2. `daily_report_post.py`: a report is known by its marker, from the workflow's login or the owner's; answers keep working when both come from the owner's login. The duration of a finished run is its own, not the time until now.
3. `daily_report_gather.py`: the earlier reports and answers are those of #1355 followed by those of the target issue.
4. `nightly-batch.yml`: the report is no longer written, put in the run summary, uploaded or posted there. The batch, its technical report and its artifacts stay as they are.
5. Timer and service templates; the runbook.

## Out of Scope
- What the report says.
- The technical batch report and the batch's artifacts: they stay public.
- The failure reports (#390, #1097, #1135).
- An access key: the job uses the login that is already on the host.

## Acceptance Criteria
- [x] AC1: each finished daily batch of main gets exactly one report on the target issue, also when the job runs twice, runs late, or two batches finished in between (oldest first).
- [x] AC2: nothing is posted unless the target repository is private and is not the source repository, and the comments of both issues could be read. The target is named only in a file on the host.
- [x] AC3: the owner's answers on #1355 still count, and so do answers on the new issue; a report is never read as an answer. The history rows go on.
- [x] AC4: a pull request number in a posted report leads to the source repository.
- [x] AC5: the workflow writes no daily report to a public place and has no job that may write to issues.
- [x] AC6: one real batch is built through the new command without posting, and equals its report on #1355 apart from the named differences.
- [ ] AC7: after the merge, the first report is on the private issue.

## Related Tickets
- TCK-20261225-THE-DAILY-BATCH-POSTS-A-PLAIN-REPORT-OF-WHAT-STANDS-OUT-EVERY-DAY (built the report)
- TCK-20261228-A-DAILY-REPORT-ABOUT-THE-AGENTS-WORK-IS-POSTED-EACH-MORNING (the pattern: target file, private check, timer)

## Related Docs
- docs/testing/nightly_batch_runbook.md

## Related Stored Artifacts
- agent-working/stored_artifacts/TCK-20261231-THE-DAILY-WORLD-REPORT-GOES-TO-A-PRIVATE-ISSUE/

## Related Code Areas
- tools/test_architecture/daily_report_{post,gather,publish}.py
- .github/workflows/nightly-batch.yml
- tools/sessions/systemd/

## Assumptions / Open Questions
- The owner installs the timer; no seat does. Until then the testing planner can run the command by hand.
- The host must be on. A missed run is made up: the job posts every batch that has no report yet.

## Durable state, lifecycle and clocks
None in the game. On the host: one target file and one lock file.

## Problem
The report is a comment on a public issue, written by the workflow. The workflow's own token cannot write to another repository.

## Approach
The batch keeps running on GitHub; a job on the host builds and posts the report with the login that is already there. This needs no key in a public repository.

## Revert Path
Revert the PR and stop the timer; the workflow posts on #1355 again.

## Implementation Notes
- `daily_report_publish` runs on the host; its safety refusals beyond the plan are listed in plan.md, "Added in the build".
- `gather.report_text` is the one builder for both the job and the try-out command. The job reads the report's data files (counting changes, history
  rows, the creature milestone files) from the host's checkout, not from the batch's commit as the workflow did, so that checkout should be current.
- The subcommands `post` and `outage` are removed; `explain` stays. A second attempt of a run is rewritten only with `--run-id`.
- Open: a seat's explanation that holds `#12` is not expanded by `explain`.

### Changed expectations
- `test_daily_report.py`: old `only the post-report job may write to issues` (writers == `post-report`); new `no job may write to issues and the
  workflow names no daily report`; reason: AC5, the host posts.
- A finished run's duration: old, minutes from its start to now; new, from its start to its end; reason: the report is now written later.

## Test Summary
Queue job q1341 on 572634eac: 488 tests passed (the report files, the batch's run and watch files, tests/static); mypy found six missing type names in the new file. Queue job q1350 on 6ce1f734a after the fix: 438 tests passed, mypy without errors. The 50 fewer are test_nightly_batch_watch.py, which only the first job listed; nothing it reads changed after it.
AC6: the report of batch 52855949012, built by the new command without posting, equals the one posted on #1355. Differences: pull request numbers name their repository, the run took 39 minutes and not 38 (its own end, not the time of writing), one empty line at the end.

## Files Changed
- `tools/test_architecture/daily_report_publish.py` (new), `daily_report_post.py`, `daily_report_gather.py`
- `.github/workflows/nightly-batch.yml`
- `tools/sessions/systemd/daily-world-report.{service,timer}` (new)
- `docs/testing/nightly_batch_runbook.md`
- `tests/unit/tools/test_daily_report_publish.py` (new), `test_daily_report.py`

## Completion Summary
The host builds and posts the daily world report on an issue of a private repository; the workflow no longer writes or posts it. Built by worker run r20261231081515-42131f, type fixes by testing-planner.
Open until the owner has merged and installed the timer: AC7, the first report on the private issue. testing-planner checks it. Until the merge the workflow posts on #1355; batches that finish between the merge and the start of the timer are made up by the first run of the job.
