---
status: active
layer: ai
authority: P1
audience: agent
artifact_type: investigation
ticket_id: TCK-20261220-BRANCH-WRITE-SET-OVERLAP-REPORT
phase: open
date: 2026-12-25
tags: [process-improvement]
---

# Investigation: overlap between live branches

- About 70 branches are checked out in worktrees on u24. The lead compares their file sets by hand to warn seats about conflicts.
- No tool does this. `ticket_overlap_check.py` and `open_ticket_overlap.py` compare ticket text, not branches.
- Reuse: `tools/sessions/launch.py` (`_worktree_entries`, imported by `status.py` and `prune_branches.py` as `worktree_entries`) lists worktrees; `tools/sessions/prune_branches.py` (`fetch_prs`, `PrData`) reads merged PR heads from `gh` and returns None when `gh` is unavailable. Do not write a second copy of either.
- PRs are squash-merged, so a merged branch still differs from its merge base. Without a filter every finished worktree would be reported. Two filters: the tip equals a merged PR head (skip the branch); the file at the tip equals the file on origin/main (skip the path, it has landed).
- Some plan.md files name their files under a heading that starts with "Files"; the format is free. Parsing can only be best effort, and the report must say how many plans gave paths.
- Read-only git calls use `--no-optional-locks` where they run `status`; the flag has no effect on `git diff` between two commits, which takes no lock.

## Docs Requiring Update
- docs/guides/cross_session_messages.md: one short paragraph, how to run the report and that it is advisory.
