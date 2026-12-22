---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261222-MONITORING-RECLOSE-WEEK-W51
phase: open
date: 2026-12-22
tags: [agent-monitoring]
---

# TCK-20261222-MONITORING-RECLOSE-WEEK-W51

## Title
Close monitoring week 2026-W51 a second time: fold the late shard and the rows left on branches and in worktrees

## Status
INPROGRESS

## Tier
hotfix

## Type
chore

## Priority
P2

## Route
R0

## Estimate
files 10; src 0; layers 0

## Request Summary
TCK-20261222-MONITORING-CLOSE-WEEK-W51 closed the week while branches still held W51 rows and said a later re-close was needed. The PRs it waited for have merged (#1206, #1203, #1232). lead-planner asked on 2026-12-22 for the re-close now, including the main checkout's untracked `lead-board-eighth-pass.tools.jsonl`.

## Scope
- Copy into this branch, as W51 shards, every W51 row of the tools and append-only kinds that sits on a ref or in a worktree of the ubuntu clone and is absent from main. The sources are only read.
- Run `make agent-monitoring-close-week WEEK=2026-W51` once and commit the result.

## Out of Scope
Any other week. Rows that exist only in u24's clone and were never pushed. Deleting a branch, worktree or source shard. The old per-branch runs and working_log shards: main already has those runs and tickets.

## Acceptance Criteria
1. week_close.py exits 0 for 2026-W51 and no canonical file is edited by hand.
2. No per-batch shard is left under data/2026-W51/, and every carried row is in the canonical files exactly once.
3. No canonical row that was on main before is lost, except a run rewritten in place by the close's duration re-derivation.
4. A second close changes nothing.

## Related Tickets
TCK-20261222-MONITORING-CLOSE-WEEK-W51

## Related Docs
docs/agent-monitoring/README.md ("Closing a finished week")

## Related Stored Artifacts
None.

## Related Code Areas
tools/agent-monitoring/week_close.py (run only, not changed)

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
No new durable state. Existing monitoring files are folded by the existing tool.

## Problem
Main still holds one late W51 shard, and 549 W51 rows sit only on branches or in worktrees, where a branch or worktree delete would lose them.

## Approach
Copy the missing rows in as ordinary shards, then run the existing close target once. No code change.

## Revert Path
Revert this ticket's PR; the added rows leave the canonical files and the late shard returns.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
