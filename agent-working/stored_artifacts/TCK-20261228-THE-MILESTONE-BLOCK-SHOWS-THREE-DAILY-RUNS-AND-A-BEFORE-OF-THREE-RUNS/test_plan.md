---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261228-THE-MILESTONE-BLOCK-SHOWS-THREE-DAILY-RUNS-AND-A-BEFORE-OF-THREE-RUNS
artifact_type: test_plan
date: 2026-12-28
tags: [testing, observability]
---

# Test plan

`tests/unit/tools/test_daily_report_growth.py` (rewrite for the new columns) and `tests/unit/tools/test_daily_report.py` (gather).

| AC | Test |
|---|---|
| 1 | three days at or over the target: reached; two of three: not reached with the count; 9.6% prints 10% but is not reached |
| 2 | a middle day without a run, and one without the numbers: a dash and "cannot be said yet"; an older good run never moves into its place |
| 2 | gather: a hand-started run on an earlier day is skipped; two scheduled runs on one day give the newest; a failed lookup gives a problem line and the report is still written |
| 1 | today's run started by hand: column shown and marked, target "cannot be said yet" |
| 3 | the three "before" runs print their own numbers, no average; a file with two runs is no column |
| 3 | the command: three summaries write the file; two, a repeated run, a run without numbers, different limits write nothing and return 2 |
| 4 | a day and a "before" with other limits: a dash |
| 5 | testing-planner renders a real page and reads its size |

Existing tests of the page and of the settings file must stay green.
