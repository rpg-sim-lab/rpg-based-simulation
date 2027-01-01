---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261231-THE-DAILY-WORLD-REPORT-GOES-TO-A-PRIVATE-ISSUE
artifact_type: test_plan
date: 2026-12-31
tags: [testing]
---

# Test plan

New `tests/unit/tools/test_daily_report_publish.py` with a fake client; changes in `tests/unit/tools/test_daily_report.py`.

| Criterion | Test |
|---|---|
| AC1 | two finished batches without a report give two posts, oldest first; a second call posts nothing; a run still going stops the list there; a skipped, a failed and an unwritten run get their own text; a run by hand that was no batch gets nothing; more than 5 waiting runs give 5 posts |
| AC1 | the lock is held: nothing is posted, exit 0 |
| AC2 | no target file, a malformed one, the source repository, a public target, an unreadable visibility, unreadable comments of either issue: nothing is posted |
| AC3 | an answer under #1355's last report still counts after a report on the new issue; an answer under a report of the owner's login counts; a report of the owner's login is not an answer; a comment with the marker from another login is ignored; history rows of both issues are kept |
| AC4 | `#12` becomes the full form in text and tables; the JSON block, backticks, web addresses, `&#35;` and `x#12` stay |
| AC5 | a static test reads the workflow: no job has `issues: write`, no step names the daily report |
| minutes | a finished run gives its own duration however late it is read |

AC6 is done by the planner: a dry run of a real batch against its comment on #1355. AC7 after the merge.
Also run: `tests/unit/tools/test_daily_report*.py`, `tests/unit/tools/test_nightly_batch*.py`, `tests/static`, `tests/tools/test_ci_*`.
