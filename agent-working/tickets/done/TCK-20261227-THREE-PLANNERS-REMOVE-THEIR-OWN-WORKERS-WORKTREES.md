---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261227-THREE-PLANNERS-REMOVE-THEIR-OWN-WORKERS-WORKTREES
phase: done
date: 2026-12-27
tags: [process-improvement, agent-monitoring]
---

# TCK-20261227-THREE-PLANNERS-REMOVE-THEIR-OWN-WORKERS-WORKTREES

## Title
Three planners remove their own workers' worktrees

## Status
DONE

## Tier
hotfix

## Type
chore

## Priority
P2

## Route
R1

## Estimate
files 10; src 0; layers 1

## Request Summary
Owner decision #1093 8098623062, relayed by lead-planner-u24 on 2026-12-27.

## Scope
The grants of testing-planner, rpg-planner and rpg-planner-ubuntu, a check in the end command, the guide line for it, the generated role cards.

## Out of Scope
Any other worktree or data delete; branches; the start limits.

## Acceptance Criteria
1. The three planners have `end_headless_worktree` with the owner's comment id; the start terms are unchanged.
2. The end command refuses a worker of another planner and changes nothing (test).
3. Every role card stays within its limit of 456 tokens; the limit is not raised.

## Related Tickets
TCK-20261226-THE-WORKER-GRANTS-OF-THREE-PLANNERS-HAVE-NO-END-DATE

## Related Docs
docs/guides/cross_session_messages.md (Removing a finished worker's worktree)

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
registries/session_authority.yaml, tools/sessions/headless_end.py, tools/sessions/card.py

## Assumptions / Open Questions
None open.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
N/A: owner decision. Found on the way: tools/sessions/headless_end.py:85 did not look at whose worker it removes. With one planner that could not go wrong; with several on one host a planner could remove another's.

## Approach
One grant entry per planner covers start and end, with both answers of the owner. The end command refuses when any run of the ticket or of the worktree has another planner.

## Revert Path
Revert the commit; the end command then refuses the three planners again.

## Implementation Notes
Written by the planner by hand. The second action put two cards over their limit, so the cards no longer show the date of a grant (it stays in the file) and "counts; see route" is now "see route". The card test checked the date; it now checks the exact list of granted actions. The ticket first declared route R2 by guess and the close check failed for missing artifacts; the route script computes R1, so the route was corrected.

## Test Summary
Light script, every tools and static test file that names the changed files: 1382 passed, 2 failed. The 2 (test_session_record_seat.py, `test_state_root_flag_*`) fail the same way without this change: a finished worker left a dangling link in the live run folder of u24 and the tests read that folder. `validate`: 0 findings; generated cards: 0 drift.

## Files Changed
- `registries/session_authority.yaml`
- `tools/sessions/headless_end.py`, `tools/sessions/card.py`, five generated cards in `tools/sessions/cards/` and those that show the shorter note
- `docs/guides/cross_session_messages.md`
- `tests/tools/test_session_headless_end.py`, `tests/tools/test_session_cards.py`

## Completion Summary
The three planners may remove the worktree of their own finished worker, and only that.
