---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261223-MONITORING-CARRY-U24-BRANCH-ONLY-ROWS-W43-TO-W51
phase: open
date: 2026-12-23
tags: [process-improvement, agent-monitoring]
---

# TCK-20261223-MONITORING-CARRY-U24-BRANCH-ONLY-ROWS-W43-TO-W51

## Title
Carry the closed-week monitoring rows that exist only on local u24 branches to main, together with the W52 close

## Status
OPEN

## Tier
hotfix

## Type
chore

## Priority
P3

## Route
R0

## Estimate
files 20; src 0; layers 0

## Request Summary
A check by agent-working-planner-u24 on 2026-12-23 compared every local branch of the u24 repository with main 35be93cec, for weeks W43 to W51, by time, session, tool and sequence number. 19,834 distinct rows are on a local branch and not on main; 18,842 of them are tool rows. The largest holder is rpg-designer-ch07-review with 7,763 (commit a2e0843b2, never pushed); rpg-off-mode-trace-slot has 2,481 and testing-planner-v1-followups 1,023. TCK-20261223-MONITORING-RECLOSE-WEEKS-W48-TO-W50 did the same for four other branches.

## Scope
1. Copy the missing rows of the hook-written kinds (tools, manual_actions, context_over, reset_boundary, governing_edits, role_boundary) from the local branches into shards of the right week. The branches are only read.
2. Close W43 to W51 again, one week at a time, and W52 for the first time once it has ended.
3. For W52, include the rows of rpg-simq-nightly (62860e6c8, which holds 758ec1363 and 475c8a2d4).

## Out of Scope
Deleting any branch. The 633 working_log, 176 runs, 75 events and 9 gate_verdicts rows the check also listed: they may be older versions of rows main has, so list them and decide each kind separately. Rows on ubuntu.

## Acceptance Criteria
1. `week_close.py` exits 0 for each week, and no canonical file is edited by hand.
2. Every carried row is present exactly once, and no week's count of exact duplicates rises.
3. No row that was on main before is lost, except a run the close re-derives in place.
4. A second close of each week changes nothing.
5. The ticket has a table per week: rows before, added, after.

## Related Tickets
Child of TCK-20261219-SEAT-COMMUNICATION-EPIC. TCK-20261223-MONITORING-RECLOSE-WEEKS-W48-TO-W50 (method), TCK-20261222-MONITORING-STORE-SWITCH-AND-WEEK-FOLD.

## Related Docs
docs/agent-monitoring/README.md ("Closing a finished week")

## Related Stored Artifacts
None.

## Related Code Areas
tools/agent-monitoring/week_close.py (run only, not changed)

## Assumptions / Open Questions
- Recount before starting; branches move and some may have landed.
- The check looked at commits only, not at uncommitted shards in worktrees.
- Done with the W52 close so that one PR carries everything. Finish the store comparison (to 2026-12-29) before that close.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
Reports for these weeks undercount several seats, most of all rpg-designer. Deleting a local branch would lose its rows for good.

## Approach
The method of the W48 to W50 re-close, on the u24 branches. No code change.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
