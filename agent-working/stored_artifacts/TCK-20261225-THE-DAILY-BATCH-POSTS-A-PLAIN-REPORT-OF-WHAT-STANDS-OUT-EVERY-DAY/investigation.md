---
status: active
layer: testing
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261225-THE-DAILY-BATCH-POSTS-A-PLAIN-REPORT-OF-WHAT-STANDS-OUT-EVERY-DAY
date: 2026-12-25
tags: [testing]
---

# Investigation

- The batch already stores what the report needs: `summary.json` (per world and seed: deaths with victim and killer, townspeople, hashes, hard
  checks), the technical report (watch results) and, per world, cause records (meals, known ways, nearby places) that expire after 14 days.
- Earlier batches are only downloadable while their artifacts live, so the report keeps its counts in a folded block of its own comment.
- Seats and the owner post from one GitHub account, so an answer counts only as an exact "number word" comment with nothing else in it.
- Cause record `food_true.places` is filtered to the reach in the header; `ways` assumes every place known and no refusal.
- Saved runs used: 51674504298 (batch) and 51546643261 (reference), 22 of 24 runs shared.
