---
status: active
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261228-THE-MILESTONE-BLOCK-SHOWS-THREE-DAILY-RUNS-AND-A-BEFORE-OF-THREE-RUNS
artifact_type: investigation
date: 2026-12-28
tags: [testing, observability]
---

# Investigation

- `daily_report_growth.lines` prints before | last | now. "Last" and "now" cover only the runs both batches have. The "before" file holds one run and does not exist yet.
- `nightly_batch_runs.Github` lists the batch runs of main (`batch_run_ids`, newest first, hand-started ones too) and reads a summary (`summary`, kept 30 days). `reference_for` already walks them.
- `daily_report_post.Gh.day` gives the report day of a run and drops the event; `report_day(created_at, event)` is the rule behind it.
- The report text goes gather.`build` -> text.`render` -> sections.`glance_section` -> growth.`lines`.
- Batches before ffda647ae have no `growth` numbers: their columns are dashes. The first full row of three comes on the third daily run after it.
