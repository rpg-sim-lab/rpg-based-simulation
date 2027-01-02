---
status: active
layer: observability
authority: P2
audience: agent
ticket_id: TCK-20270102-THE-REVIEW-RECORD-SHOWS-NEEDS-AND-THE-RUNNING-ACTION
artifact_type: investigation
tags: []
---
# Investigation

- `review_record_rows.body_fields` is the one dict of changing body fields; `review_record._tick_row` is the one place that writes only what changed.
- The running action is `EntityState.action` (`core/action_record.ActionRecord`). It always has a target and an `until_tick`.
- The bar: the apply step adds `readiness_speed * min(hunger scale, sleep scale)` below `full_readiness()`, nothing while `action_apply.bar_waits`. `engine/blow_time.bar_rate`
  works out the first part and only reads, so the record asks it.
- Occupation is read at `body_facts` only. The server route returns the file's bytes, so new fields pass through; `tools/rpg_measure/review_record_reader.py` ignores unknown ones.
