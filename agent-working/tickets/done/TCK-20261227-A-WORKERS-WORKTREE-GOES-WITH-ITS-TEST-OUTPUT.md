---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261227-A-WORKERS-WORKTREE-GOES-WITH-ITS-TEST-OUTPUT
phase: done
date: 2026-12-27
tags: [process-improvement, agent-monitoring]
---

# TCK-20261227-A-WORKERS-WORKTREE-GOES-WITH-ITS-TEST-OUTPUT

## Title
A finished worker's worktree can be removed when tests ran in it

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
files 6; src 0; layers 1

## Request Summary
Finding of the ubuntu lead, relayed by lead-planner-u24 on 2026-12-27: `headless_cli end` refused a merged, clean worker worktree because of ignored test output.

## Scope
Which ignored files the end command may remove with the worktree, its refusal text and what it prints; the guide; tests.

## Out of Scope
Any delete outside the worker's worktree; `tmp/config_change.log`, virtual environments and other ignored files, which still refuse.

## Acceptance Criteria
1. Listed test folders and uncited, automatically named runs newer than the worker's first run go with the worktree, and `end` prints them (test).
2. A cited run, an older run, a run with a chosen name and any unlisted ignored file refuse and change nothing (tests).
3. A place that cannot be searched for citations refuses (test).

## Related Tickets
TCK-20261222-HEADLESS-RUN-END-WORKTREE-REMOVAL-AND-ROSTER-FIELDS, TCK-20261227-THREE-PLANNERS-REMOVE-THEIR-OWN-WORKERS-WORKTREES, TCK-20261226-GUILD-TARGETS-COME-FROM-KNOWN-HALLS (the refused worktree)

## Related Docs
docs/guides/cross_session_messages.md (Removing a finished worker's worktree)

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
tools/sessions/headless_end.py, tools/sessions/headless_end_output.py, tools/sessions/headless_cli.py

## Assumptions / Open Questions
None open. Known limit: a citation that is only in an uncommitted file of another worktree is not seen.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
tools/sessions/headless_end.py:173 knew caches and generated copies only, so any worktree in which a worker ran tests was refused. The owner's condition (#1093 8098623062) is that nothing unsaved is lost; `data/runs/` can hold a result that a ticket or PR cites.

## Approach
A short written list names the folders each test run writes again. Each run in `data/runs/` is judged alone: automatic name, every file newer than the worker's first run, id cited nowhere. The search covers origin/main, every checked-out branch, the PR, the worker's reports and the handover notes. Everything else refuses as before.

## Revert Path
Revert the commit; the end command then refuses every worktree with test output again.

## Implementation Notes
Written by the planner by hand. The list and the two run-name forms were checked against the folder names ubuntu sent and against the code that writes them. The import linter's cache joined the known caches. An unlisted folder is now named once in the refusal, not file by file.

## Test Summary
Light script, the seven tools test files that name the changed files: 304 passed. Read-only trial of the new check on five real worktrees of u24: test output and 8 automatic runs accepted in two, a named nightly batch run refused, other seats' environments refused; the citation search takes about 20 to 30 seconds. The real `end` on ubuntu's folder has not been run; that is rpg-planner-ubuntu's after the merge. Code health: OK.

## Files Changed
- `tools/sessions/headless_end_output.py` (new)
- `tools/sessions/headless_end.py`, `tools/sessions/headless_cli.py`
- `docs/guides/cross_session_messages.md`
- `tests/tools/test_session_headless_end.py`

## Completion Summary
The end command removes a merged worker's worktree with its plain test output, and still refuses anything that could be a result somebody needs.
