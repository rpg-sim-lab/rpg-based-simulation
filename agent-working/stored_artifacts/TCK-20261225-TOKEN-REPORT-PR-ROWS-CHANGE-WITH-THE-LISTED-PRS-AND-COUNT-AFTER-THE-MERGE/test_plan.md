---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261225-TOKEN-REPORT-PR-ROWS-CHANGE-WITH-THE-LISTED-PRS-AND-COUNT-AFTER-THE-MERGE
artifact_type: test_plan
date: 2026-12-29
tags: [process-improvement]
---

# Test plan: TCK-20261225-TOKEN-REPORT-PR-ROWS-CHANGE-WITH-THE-LISTED-PRS-AND-COUNT-AFTER-THE-MERGE

1. A turn that names two PRs: the row of one PR is the same when it is listed alone and with the other.
2. A message after the merge is in the new column and not in the total.
3. A printed PR older than the set gives the warning.
4. A failing `gh` prints the reason and no per-PR table.
