---
status: active
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20270102-THE-REVIEW-RECORD-SHOWS-NEEDS-AND-THE-RUNNING-ACTION
artifact_type: plan
tags: []
---
# Plan

1. `review_record_rows`: `BODY_FIELDS`, one frozen entry per fact (name, how it is read, the setting naming its step, its "has it changed" question, equality by default).
2. New entries: `hunger`, `sleep_debt` (step `need_step`: 5 in the settings file), `action`, `occupation`, `readiness` [value, gain]; the gain is the difference of the two states: the import contract
   keeps observability out of `engine.blow_time`, and the ruling's fallback applies.
3. Writer: it remembers each field's last written value and tick; `readiness` is written only when it leaves value + gain x ticks, capped at full. The header gains `full_readiness`.
4. Doc, tests, one scene. The file's growth is measured through the queue.
