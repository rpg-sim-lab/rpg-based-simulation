---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261228-THE-MILESTONE-BLOCK-JUDGES-THREE-RUNS-WITH-DIFFERENT-SEEDS
artifact_type: test_plan
date: 2026-12-28
tags: [testing, observability]
---

# Test plan

`tests/unit/tools/test_daily_report_growth.py` (rewrite what the new form changes) and `tests/unit/tools/test_daily_report.py`.

| AC | Test |
|---|---|
| 1 | three "after" runs at or over the target: reached; two of three: not reached with the count; 9.6% prints 10% and is not reached |
| 4 | three daily runs far over the target and no "after": not measured yet; the same with an "after" below: not reached |
| 2 | the command, one case each: two or four runs, a run twice, two commits, a shared seed, other worlds, a missing cell, a cell twice, a cell without the numbers, other limits, an unreadable summary, a summary without `sha`: returns 2, one line, no file |
| 2 | with `--same-seeds-as`: other seeds, other worlds, other limits, the same commit, an unreadable "before": the same |
| 2 | "before" and "after" with the same pairs given in another order are accepted and read back sorted |
| 3 | the block shows three "before" and three "after" columns with their seeds and own numbers, both commits, and with "after" only today beside them |
| 3 | testing-planner writes the "before" file from the three real runs |
| 5 | testing-planner renders a real page with both files and reads its size |

Existing tests of the page must stay green.
