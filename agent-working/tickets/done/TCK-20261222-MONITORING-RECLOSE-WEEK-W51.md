---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261222-MONITORING-RECLOSE-WEEK-W51
phase: done
date: 2026-12-22
tags: [agent-monitoring]
---

# TCK-20261222-MONITORING-RECLOSE-WEEK-W51

## Title
Close monitoring week 2026-W51 a second time: fold the late shard and the rows left on branches and in worktrees

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P2

## Route
R0

## Estimate
files 8; src 0; layers 0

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
- Base origin/main d4b3f3b4c (#1232). Close commit c3c389191. Raw output: /data/vboxuser/Work/aw-out/week_reclose_W51.out, second run week_reclose_W51_second.out.
- 549 rows carried as 23 shards: tools 535, governing_edits 7, reset_boundary 3, manual_actions 2, context_over 2. The largest sources are origin/testing-planner-parking, rpg-ubuntu-hash-cadence-ticket (local only) and aw-doc-citation-resolver; 6 rows are the main checkout's lead-board-eighth-pass shard. Every row is dated in W51 and none shares timestamp, session and tool with a row main already had.
- tools.jsonl: 17351 rows, plus 44 from the late shard already on main, plus 535, is 17930. No exact duplicate was dropped.
- One run was rewritten in place by the close: TCK-20261220-HOOK-SEARCH-REMINDER-WIRE-NARROWED-HOOK, duration unknown to 69 s (duration_rederived).
- Limit: rows that exist only in u24's clone and were never pushed are not included.
- The branch also carries W52 rows, including the PR-batching Review row the retired ubuntu implementer seat left uncommitted.

## Test Summary
No code changed. week_close.py exit 0; the second run exit 0 with identical file hashes. A before/after comparison found each carried row exactly once and no lost row except the re-derived run. Main-integrity (report only): the W51 per-batch shard finding is gone; the only new finding was this ticket while it was in inprogress/.

## Files Changed
agent-working/agent-monitoring/data/2026-W51/ (one late shard removed, six canonical files updated), agent-working/agent-monitoring/data/2026-W52/ (this seat's and the retired implementer's rows).

## Completion Summary
2026-W51 is closed again with the 44 late-shard rows and 549 rows that were only on branches or in worktrees. No W51 shard is left on this branch.
