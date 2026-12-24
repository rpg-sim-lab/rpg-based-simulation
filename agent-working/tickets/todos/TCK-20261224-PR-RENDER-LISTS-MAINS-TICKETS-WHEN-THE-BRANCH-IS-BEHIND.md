---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261224-PR-RENDER-LISTS-MAINS-TICKETS-WHEN-THE-BRANCH-IS-BEHIND
phase: open
date: 2026-12-24
tags: [process-improvement]
---

# TCK-20261224-PR-RENDER-LISTS-MAINS-TICKETS-WHEN-THE-BRANCH-IS-BEHIND

## Title
The PR body no longer lists tickets that only main changed when the branch is behind main

## Status
OPEN

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 2; src 0; layers 1

## Request Summary
PR #1277 was one commit behind main. Its rendered body listed TCK-20261224-GIT-HOOK-INSTALLER-WORKS-WITH-PREK-0-6 under "Filed tickets" and in a discovery warning. The branch never touched that ticket: main had just closed it with #1271. lead-planner found the row in review, and it was removed by hand. lead-planner asked for this ticket.

## Scope
In `tools/delivery/pr_render.py`, three functions read `git diff <base>..HEAD`, which compares two trees, so what main changed since the merge base shows as this branch's change:
1. `discover_changed_ticket_ids` (the mismatch warning);
2. `discover_filed_ticket_paths` ("Filed tickets");
3. `discover_changed_files` (the no-ticket summary, and any other caller).

Report a path only when the branch changed it since the merge base (`<base>...HEAD`) and it still differs from the base (`<base>..HEAD`).

## Out of Scope
- `discover_governing_files`: already uses three dots.
- `tools/delivery/ci_triage_classifier.py` also reads a two-dot diff. Check whether it is wrong in the same way; if so, fix it here only when it is the same small change, else say so in this ticket.

## Acceptance Criteria
1. In a real git repository in a test: a branch behind a main that closed, filed and edited tickets reports none of them, in all three functions.
2. In the same test: a branch whose earlier commits already landed on main as a squash merge does not report the landed files. Three dots alone would.
3. What the branch itself files, closes or edits is still reported, and a pure rename is still not.
4. A failed git call behaves as today.

## Related Tickets
TCK-20261224-DOCS-FOLLOW-THE-NEW-GAME-LOGIC-CHECKING-RULES (the PR that showed it)

## Related Docs
docs/guides/delivery_process.md, "PR Lifecycle"

## Related Stored Artifacts
None.

## Related Code Areas
tools/delivery/pr_render.py, tests/tools/test_delivery_pr_render.py

## Assumptions / Open Questions
- The docstring of `discover_governing_files` says the two-dot form was kept for the other callers; update it with the change.

## Durable state, lifecycle and clocks
None.

## Problem
A PR body names tickets the PR does not touch. `--check` agrees with the wrong text, because it uses the same functions.

## Approach
Take the paths that are in both diffs.

## Revert Path
Revert the commit.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
