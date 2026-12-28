---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261228-THE-DAILY-REPORT-SHOWS-HOW-FAR-CREATURES-OF-ONE-KIND-GROW-APART
artifact_type: test_plan
date: 2026-12-28
tags: [testing, observability]
---

# Test plan

`tests/unit/tools/test_nightly_batch_growth.py` (new), built rows:
- Three bodies of one kind, work and level give 3 pairs; exactly 10% apart counts, just below does not.
- Another kind, work or level makes no pair; level 1 makes none. Work None pairs with work None.
- `grown` and the highest level; a kind without pairs keeps its row with zeros.
- `Activity`: the last level and full health count, also of a body that died; the limits come from the settings; the other numbers of the summary are unchanged.

`tests/unit/tools/test_daily_report_growth.py` (new), built cells:
- Both tables with hand-computed numbers; two runs are added before the division; two kinds with one page name are one row.
- No "before" file: no column. With one: its run number and its numbers stand in the column.
- A run without `growth`, and other limits, show a dash on that side only, never 0.
- No pairs on one side: a dash there; no pairs on any side: no row in table 1.
- `main` writes a file that `read_before` reads back, and refuses a batch with a run that has no `growth`.

`tests/unit/tools/test_daily_report_score.py`: the page has the sub-section.

Run by testing-planner: AC 5 on the kept records, AC 6 on the rendered page.
