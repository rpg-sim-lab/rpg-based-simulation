---
status: active
layer: strategy
authority: P1
audience: agent
ticket_id: TCK-20261224-THE-SCORE-A-BODY-KEEPS-ON-ITS-CURRENT-GOAL-IS-THIS-PASSS-SCORE
artifact_type: investigation
phase: inprogress
date: 2026-12-24
tags: [cognition]
---

# TCK-20261224-THE-SCORE-A-BODY-KEEPS-ON-ITS-CURRENT-GOAL-IS-THIS-PASSS-SCORE: investigation

Read at main d1c3f7e59.
- `evaluate_project_switch` already compared a live score (`with_live_current_score`); nothing stored it.
- `StrategicUpdate.projects_add_or_update` writes whole records, so a refresh through it could undo another writer's end or objective change in the same tick.
- `is_noop` and `merge` list every field by hand. Capacity enforcement rebuilds the update with `replace`, which keeps a new field.
- Two guard tests read `evaluate_strategic_intent` with `inspect.getsource`, so the body keeps that name.
