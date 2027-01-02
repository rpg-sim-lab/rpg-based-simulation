---
status: active
layer: simulation
authority: P2
audience: agent
ticket_id: TCK-20270102-THE-DAILY-REPORT-SEES-LONG-STANDS-AND-ACTS-THAT-NEVER-END
artifact_type: plan
tags: []
---
# Plan

Written after the code was read and the first files were written, not before.

1. `nightly_batch_restarts`: join the record's actions with the run's `action_stopped` events; a body with three stops in a row of one act on one target counts once per
   act and reason. `nightly_batch_metrics` puts it in the cell; `daily_report_restarts` shows it.
2. `StandSum` takes the species without needs and gives their stands as `without_needs`; the stand section names the number.
3. An older batch has neither key and shows a dash.
