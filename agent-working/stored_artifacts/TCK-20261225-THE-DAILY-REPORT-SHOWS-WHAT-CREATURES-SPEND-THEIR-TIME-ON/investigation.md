---
status: active
layer: testing
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261225-THE-DAILY-REPORT-SHOWS-WHAT-CREATURES-SPEND-THEIR-TIME-ON
date: 2026-12-25
tags: [testing]
---

# Investigation

Read at 5b852567233e7b5b846cd6dc26aff1b0c7fd280b (review record, not on main yet). Static reading; nothing run.

- The record has body rows (id, species as `kind`, birth tick; no culture), full `key` rows every 100 ticks and per-tick rows with changed fields
  only, death and gone marks, and a footer. A goal is `{project_kind, objective_kind, target_body}` or null.
- A party follower's project kind can be the leader's objective kind.
- The report job does not download the review records; the shard job reads every line when it keeps them.
- A cut record is classified in the summary cell (`review_record`); the footer tick says how far the run got. `ticks_per_day` is in the cell document.
- The cause record of the same run has lifespans but no goals or positions.
- No full-run review record exists on this machine; only the 40-tick test fixture.
