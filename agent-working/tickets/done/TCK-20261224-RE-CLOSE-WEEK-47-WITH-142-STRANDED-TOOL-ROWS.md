---
status: historical
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261224-RE-CLOSE-WEEK-47-WITH-142-STRANDED-TOOL-ROWS
phase: done
date: 2026-12-24
tags: []
---

# TCK-20261224-RE-CLOSE-WEEK-47-WITH-142-STRANDED-TOOL-ROWS

## Title
Re-close week 47 with 142 stranded tool rows

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P3

## Route
R2

## Estimate
files 2; src 0; layers 0

## Request Summary
Finding of rpg-planner-ubuntu, 2026-12-24: 142 tool rows of 2026-11-18 and 11-19 never reached main. They sit in four untracked per-branch files in the worktree `rpg-ubuntu-2`, whose week 47 is already closed. None of the 142 is in any `tools.jsonl` on main.

## Scope
1. Copy the four files into `agent-working/agent-monitoring/data/2026-W47/`, unchanged.
2. Run the week close for 2026-W47, the tool's late-shard path.

## Out of Scope
Editing a row. Any other week. The week's closure integration rows (`--no-integration`).

## Acceptance Criteria
1. The folded file has all its previous lines, in the same order, plus exactly these 142; each new line equals its source line.
2. A second close changes nothing, and no per-branch file is left in the week's folder.
3. rpg-planner-ubuntu is told when it is on main, so the originals in `rpg-ubuntu-2` may go.

## Related Tickets
TCK-20261222-RE-CLOSE-WEEK-43-WITH-EIGHT-STRANDED-GATE-VERDICT-ROWS (same procedure), TCK-20261001-MONITORING-WEEK-CLOSE-COMMAND

## Related Docs
docs/agent-monitoring/README.md, "Closing a finished week"

## Related Stored Artifacts
None.

## Related Code Areas
agent-working/agent-monitoring/data/2026-W47/

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None.

## Problem
142 tool calls of two November days are missing from the week 47 record.

## Approach
The week close folds a late file like any other and drops exact duplicates.

## Revert Path
Revert the commit; the source files stay until it is on main.

## Implementation Notes
The four files (8, 5, 107 and 22 rows) copied and `python3 tools/agent-monitoring/week_close.py --week 2026-W47 --no-integration` run. Only `tools.jsonl` changed; the sweep of the main checkout added nothing. Left for after the merge (AC3): tell rpg-planner-ubuntu.

## Test Summary
20,240 lines before, 20,382 after; the old lines are unchanged and in order; the 142 new lines equal the source lines; no per-branch file is left; a second close left the same sha1 (5c5a816a3ea08a409bb5178199146bcdd4e9aadc).

## Files Changed
- `agent-working/agent-monitoring/data/2026-W47/tools.jsonl` (+142 rows)

## Completion Summary
The 142 stranded tool rows of 2026-11-18 and 11-19 are in the week 47 record.
