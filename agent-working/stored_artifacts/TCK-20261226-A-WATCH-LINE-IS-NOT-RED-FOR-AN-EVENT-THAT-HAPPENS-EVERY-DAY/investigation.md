---
status: active
layer: testing
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261226-A-WATCH-LINE-IS-NOT-RED-FOR-AN-EVENT-THAT-HAPPENS-EVERY-DAY
date: 2026-12-26
tags: [testing]
---

# Investigation

- `tools/test_architecture/nightly_batch_watch.py` judged a line from this batch's cells only, so any event named after `wrong=` that ordinary runs write
  turned the line red (#1345, `wrong=combat_damage`).
- The report job already holds the reference batch summaries; the first one is the last good batch whose sha starts the merge list.
- The daily report builds watch items from the "seen and wrong" and "seen and fine" rows only, so another result word adds no item and asks no answer.
- Saved data: the summary of batch 51674504298 has no `events` or `rows` per cell (recorded before those counts existed). Against it, #1345 reads
  "counts cannot be read", not "was in the last good batch too".
