---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261225-TOKEN-REPORT-PR-ROWS-CHANGE-WITH-THE-LISTED-PRS-AND-COUNT-AFTER-THE-MERGE
artifact_type: investigation
date: 2026-12-29
tags: [process-improvement]
---

# Investigation: TCK-20261225-TOKEN-REPORT-PR-ROWS-CHANGE-WITH-THE-LISTED-PRS-AND-COUNT-AFTER-THE-MERGE

- The matcher is built from the PRs that are printed, so a turn that names several PRs is split between the printed ones only.
- A message matched by branch stops counting at the merge; a message matched by name does not.
