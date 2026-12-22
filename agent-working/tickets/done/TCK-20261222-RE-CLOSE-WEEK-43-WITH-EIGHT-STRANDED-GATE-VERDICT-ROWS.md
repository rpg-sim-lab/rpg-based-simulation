---
status: historical
layer: observability
authority: P1
audience: agent
ticket_id: TCK-20261222-RE-CLOSE-WEEK-43-WITH-EIGHT-STRANDED-GATE-VERDICT-ROWS
phase: done
date: 2026-12-22
tags: []
---

# TCK-20261222-RE-CLOSE-WEEK-43-WITH-EIGHT-STRANDED-GATE-VERDICT-ROWS

## Title
Re-close week 43 with eight stranded gate-verdict rows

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
Finding of rpg-planner, 2026-12-22: eight `gate_verdicts` rows of 2026-10-20 never reached main. They were left in two rpg worktrees that are now deleted. Checked by agent-working-planner-u24: none of the eight ids is in the folded file on main (227 ids).

## Scope
1. Copy `rpg-d80c.gate_verdicts.jsonl` (6 rows) and `rpg-kernel-validates-flags-first.gate_verdicts.jsonl` (2 rows) from `/mnt/data2/tmp-u24/worktree-delete-2026-12-22/` into `agent-working/agent-monitoring/data/2026-W43/`, unchanged.
2. Run `make agent-monitoring-close-week WEEK=2026-W43`, the tool's late-shard path.

## Out of Scope
Editing a row, or the folded file by hand. Any other week. Recording outcomes for these old verdicts.

## Acceptance Criteria
1. The folded file on the branch has all its previous lines, in the same order, plus exactly these eight; each new line equals its source line.
2. A second close changes nothing, and no per-branch file is left in the week's folder.
3. Any other file the close changes is listed in the PR body with its row count, or left out if it is not part of this ticket.
4. rpg-planner is told when it is on main, so it can delete its two source files.

## Related Tickets
TCK-20261001-MONITORING-WEEK-CLOSE-COMMAND

## Related Docs
docs/agent-monitoring/README.md, "Closing a finished week"

## Related Stored Artifacts
None.

## Related Code Areas
agent-working/agent-monitoring/data/2026-W43/

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None.

## Problem
Eight gate results of two October tickets are missing from the record.

## Approach
The week close folds a late file like any other and drops exact duplicates.

## Revert Path
Revert the commit; the source files stay until it is on main.

## Implementation Notes
Both source files copied unchanged into the week folder and `make agent-monitoring-close-week WEEK=2026-W43` run. The only file it changed is `gate_verdicts.jsonl`. Still to do after merge (AC4): tell rpg-planner it is on main, so it can delete its two source files under `/mnt/data2/tmp-u24/worktree-delete-2026-12-22/`.

## Test Summary
230 lines before, 238 after; the old lines are unchanged and in order; the 8 new lines equal the 6 + 2 source lines; no per-branch file is left in the week folder; a second close changed nothing.

## Files Changed
- `agent-working/agent-monitoring/data/2026-W43/gate_verdicts.jsonl` (+8 rows)

## Completion Summary
The eight stranded gate-verdict rows of 2026-10-20 are in the week 43 record.
