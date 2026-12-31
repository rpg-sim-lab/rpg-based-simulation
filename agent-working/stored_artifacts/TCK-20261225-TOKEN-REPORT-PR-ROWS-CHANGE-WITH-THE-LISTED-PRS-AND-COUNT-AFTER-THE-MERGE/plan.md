---
status: active
layer: ai
authority: P2
audience: agent
ticket_id: TCK-20261225-TOKEN-REPORT-PR-ROWS-CHANGE-WITH-THE-LISTED-PRS-AND-COUNT-AFTER-THE-MERGE
artifact_type: plan
date: 2026-12-29
tags: [process-improvement]
---

# Plan: TCK-20261225-TOKEN-REPORT-PR-ROWS-CHANGE-WITH-THE-LISTED-PRS-AND-COUNT-AFTER-THE-MERGE

1. Build the matcher from every merged PR that `gh` returned, up to `--until`. `--prs` only picks the rows to print.
2. For messages matched by name, a PR counts only until its merge, like the branch rule. What comes later goes into its own column.
3. The report says how many PRs the set holds and the merge day of the oldest one, and warns when a printed PR is older than that.
4. When `gh` fails, nothing changes: the reason is printed and there is no per-PR table.
5. Update the same README section.

Changes made at build (2026-12-29):
- Step 1 needs the ticket ids of every PR of the set, and `gh` gives files one PR per call. They come from the squash commits `(#N)` on the local `origin/main` in one `git log`; `--pr-data` files are used where given.
- Step 3: a printed PR is always inside the set, so "older" means opened before the oldest merge of the set.
- A `--prs` PR merged after `--until` is not listed, and the report says so.
- The per-line table per PR takes the same counted shares.

Scope guard: the per-seat table and the cut metrics stay as they are.
Acceptance map: AC1 step 1; AC2 step 2; AC3 the planner, on the host; AC4 step 4.
