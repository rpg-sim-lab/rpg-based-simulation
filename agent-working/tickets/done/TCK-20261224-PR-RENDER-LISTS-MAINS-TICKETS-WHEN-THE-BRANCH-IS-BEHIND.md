---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261224-PR-RENDER-LISTS-MAINS-TICKETS-WHEN-THE-BRANCH-IS-BEHIND
phase: done
date: 2026-12-24
tags: [process-improvement]
---

# TCK-20261224-PR-RENDER-LISTS-MAINS-TICKETS-WHEN-THE-BRANCH-IS-BEHIND

## Title
The PR body no longer lists tickets that only main changed when the branch is behind main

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
4. A failed git call behaves as today: no result when the tree diff fails, and the tree diff's result when only the merge-base diff fails.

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
A PR body names tickets the PR does not touch (`tools/delivery/pr_render.py:120`, `:138` and `:147` at 6d9c776a4). `--check` agrees with the wrong text, because it uses the same functions.

## Approach
Take the paths that are in both diffs.

## Revert Path
Revert the commit.

## Implementation Notes
- `_changed_since_merge_base` returns the paths that are in both diffs; the three functions use it.
- The tree diff runs with `--no-renames`: a test showed git pairing a ticket only main has with one the branch filed, which hid the branch's ticket.
- `ci_triage_classifier.py` had the same defect: a file only main changed could make a CI failure look like the branch's own. It now uses three dots. The squash-merge case is left there: it can only list more of the branch's own files.

## Test Summary
- 5 new test cases, 3 of them on real git repositories; two existing tests now assert the corrected result. The behind-main test fails on the old code.
- Replay of PR #1277's real commits (head 0aed613f9, main at e218e82b6): the old code reports 35 changed tickets, 1 filed ticket and 92 files; the new code reports the 2 tickets the branch touched, none filed, 14 files.
- Every test file that names these tools or `pr_body_lint`: 471 passed.

## Files Changed
- `tools/delivery/pr_render.py`, `tools/delivery/ci_triage_classifier.py`
- `tests/tools/test_delivery_pr_render.py`, `tests/tools/test_delivery_ci_triage_classifier.py`

## Completion Summary
A PR body lists only the tickets and files that its own branch changed, also when the branch is behind main or part of it already landed by squash merge. CI failure triage no longer counts main's changes as the branch's.
