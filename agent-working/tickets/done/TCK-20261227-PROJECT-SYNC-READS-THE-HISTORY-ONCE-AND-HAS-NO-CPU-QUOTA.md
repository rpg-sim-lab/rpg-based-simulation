---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261227-PROJECT-SYNC-READS-THE-HISTORY-ONCE-AND-HAS-NO-CPU-QUOTA
phase: done
date: 2026-12-27
tags: [process-improvement]
---

# TCK-20261227-PROJECT-SYNC-READS-THE-HISTORY-ONCE-AND-HAS-NO-CPU-QUOTA

## Title
The hourly Project sync reads the git history once and can no longer jam the user manager

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P1

## Route
R1

## Estimate
files 7; src 0; layers 1

## Request Summary
Finding of the ubuntu lead, passed on by lead-planner-u24, 2026-12-27: the sync ran one `git log` per closed ticket; its service sat throttled at its CPU quota, its killed processes could not exit, and no `systemd-run --user` program could start, so no worker could run.

## Scope
The done dates of the sync; the CPU limit in both service templates; their tests; the timer section of the sync guide.

## Out of Scope
The installed units on both hosts (the owner's); the ubuntu timer (off until one run by hand there ends normally); the `git status` reads, two per worktree.

## Acceptance Criteria
1. One git call gives the done dates of all tickets, equal to the old ones (test on a small repository; comparison on the real one).
2. No service template has a CPU quota (test).

## Related Tickets
TCK-20261115-PROJECT-SYNC-HOST-TIMER

## Related Docs
docs/guidelines/session_roles/project_sync_dry_run.md

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
tools/sessions/

## Assumptions / Open Questions
Not explained: why one `git log` used 1h29m of CPU on ubuntu. The code stops each git call after 60 s, and the same call takes 0.23 s on u24. The lead's reading, not proven: the throttle also froze the parent, so its stop never fired.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
tools/sessions/project_sync.py:314 started a `git log` over the whole history for each closed ticket, and tools/sessions/systemd/project-sync.service:15 held the run to a quarter of a CPU.

## Approach
One `git log` over the done folder gives every date. `--no-renames` keeps a ticket moved inside done/ counted as added there, as before. The quota becomes a low CPU weight: the job still gives way to others, but a killed process always gets the CPU it needs to exit. The graph rebuild template had the same quota and gets the same change.

## Revert Path
Revert the commit; the sync is slow again. The installed units change only when the owner copies them.

## Implementation Notes
Written by the planner by hand. If the one call fails, no ticket has a date: nothing is archived or created from it and each such ticket on the board gets a note, as before.

## Test Summary
Light script, the tools and static test files that name the sync, its units or the graph rebuild, and the path guard: passed (660 together with the tests of the other ticket in this PR). Code health check OK. The project-sync unit passes `systemd-analyze --user verify`. On the real history the dates of 400 sampled tickets are identical (103 s in single calls, 0.7 s for all 3,969 in one). A dry run on u24 with the old and the new code printed the same plan; CPU 88 s before, 42 s after. The rest is mostly `git status` in about 80 worktrees.
Known gap: not run on ubuntu; the new units are not installed anywhere yet.

## Files Changed
- `tools/sessions/project_sync.py`
- `tools/sessions/systemd/project-sync.service`, `tools/sessions/systemd/graph-rebuild.service`
- `docs/guidelines/session_roles/project_sync_dry_run.md`
- `tests/tools/test_session_project_sync.py`, `tests/tools/test_session_project_sync_all_lanes.py`, `tests/tools/test_project_sync_systemd_templates.py`

## Completion Summary
The sync needs about half the CPU and its service has no quota to be stuck in.
