---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20270101-THE-GATE-BASELINE-ACCEPTS-A-RULING-ON-THE-PRESENT-OWNER-LOG
phase: done
date: 2027-01-01
tags: [testing]
---

# TCK-20270101-THE-GATE-BASELINE-ACCEPTS-A-RULING-ON-THE-PRESENT-OWNER-LOG

## Title
The gate baseline accepts an owner ruling on the present owner log

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 4; src 0; layers 1

## Request Summary
Source: agent-working-planner-u24, 2026-12-31. Status: in work.

The owner log moved from #1045 to #1093 and then to rpg-private#2 (8248514558). The check that lets the owner name a baseline as its milestone's reference still took only #715 and #1045, so a new ruling would be refused.

## Scope
The accepted logs in `rpg_gate_baseline.py`, its messages and help text, policy rule 10, the format page and the tests.

## Out of Scope
Any baseline file, threshold or other rule of the gate.

## Acceptance Criteria
- A ruling cited on each of the four logs names a milestone's reference and passes the lint.
- A ref on any other issue, also another issue of the private repository, is refused and the message names the logs.

## Related Tickets
- TCK-20261204-A-MILESTONE-BASELINE-ACCEPTS-AN-OWNER-RULING-ON-THE-CURRENT-APPROVALS-ISSUE (the same step for #1045)

## Related Docs
- docs/plans/test_architecture/reference/baseline_change_policy.md
- docs/plans/test_architecture/reference/rpg_gate_baseline_format.md

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
`tools/test_architecture/rpg_gate_baseline.py`

## Assumptions / Open Questions
The tool checks the form of a ref, not that the comment exists or is the owner's. That was so before.

## Problem
The gate's baseline tool refused an owner ruling that is logged where owner rulings are logged today.

## Approach
One tuple of logs, as they are cited, in place of the tuple of issue numbers; every message is made from it.

## Durable state, lifecycle and clocks
N/A: no game state.

## Revert Path
Revert the commit.

## Implementation Notes
`APPROVAL_ISSUES` is now `APPROVAL_LOGS`, because the newest log is in another repository and has no bare number.
- Three older type errors in the same file are mended without a change in what it does.

## Test Summary
Queued check q1428 on d096b9805: 497 passed (baseline, report and candidate tests of the gate, static checks), mypy clean.

## Files Changed
- `tools/test_architecture/rpg_gate_baseline.py`
- `tests/unit/tools/test_rpg_gate_baseline.py`
- the two documents above

## Completion Summary
The baseline tool takes an owner ruling cited on #715, #1045, #1093 or rpg-private#2, and refuses every other issue.
