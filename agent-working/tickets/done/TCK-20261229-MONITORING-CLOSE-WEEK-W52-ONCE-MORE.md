---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261229-MONITORING-CLOSE-WEEK-W52-ONCE-MORE
phase: done
date: 2026-12-29
tags: [agent-monitoring]
---

# TCK-20261229-MONITORING-CLOSE-WEEK-W52-ONCE-MORE

## Title
Close monitoring week 2026-W52 once more with the rows that came with later merges

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P3

## Route
R1

## Estimate
files 20; src 0; layers 0

## Request Summary
W52 was closed on 2026-12-28 while some branches with W52 closure rows were still open. The last of them, the testing to-do review, merged on 2026-12-29. Its rows and those of two other branches still sit in shard files and not in the weekly files.

## Scope
Run `week_close.py` for 2026-W52 on a tree that has main 765faba3fc.

## Out of Scope
W53, which ends on 2027-01-03. Older weeks. Rows of tickets that never landed.

## Acceptance Criteria
1. The close exits 0 and no weekly file is edited by hand.
2. No row that was on main before is lost, and no row is there twice because of this close.
3. A second close changes nothing.
4. No hook-written W52 row is only on another branch or in a worktree of this host.

## Related Tickets
TCK-20261223-MONITORING-CARRY-U24-BRANCH-ONLY-ROWS-W43-TO-W51 (the first W52 close), TCK-20261219-SEAT-COMMUNICATION-EPIC

## Related Docs
docs/agent-monitoring/README.md ("Closing a finished week")

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
tools/agent-monitoring/week_close.py (run only, not changed)

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
The weekly files and the working-log CSV miss 24 closures of W52 until their shards are folded.

## Approach
The close command of the guide. Every monitoring row of W43 to W52 is compared before and after.

## Revert Path
Revert the commit.

## Implementation Notes
- Fourteen shard files folded: 24 runs, 191 events, 42 gate verdicts. 24 working-log rows went into the CSV.
- 27 closure rows added; the close reports 31 closures as not yet merged or read.
- The hook-written kinds did not change. A read-only search of all local and origin branches and all worktrees found no such W52 row outside main.

## Test Summary
- Row comparison before and after: no run, event, gate-verdict, closure or hook-written row lost, no new exact duplicate; W43 to W51 unchanged.
- Second close: exit 0, same tree id.

## Files Changed
- `agent-working/agent-monitoring/data/2026-W52`, `agent-working/tickets/working_log.csv`

## Completion Summary
W52 is closed with everything main has for it. It needs another close only if a branch with W52 rows merges later.
