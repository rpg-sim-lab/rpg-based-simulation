---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261227-END-KNOWS-WHAT-AN-ORDINARY-TEST-RUN-LEAVES
phase: done
date: 2026-12-27
tags: [process-improvement, agent-monitoring]
---

# TCK-20261227-END-KNOWS-WHAT-AN-ORDINARY-TEST-RUN-LEAVES

## Title
Removing a finished worker's worktree accepts four more things ordinary test runs leave behind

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
files 3; src 0; layers 1

## Request Summary
Finding of rpg-planner-ubuntu, passed on by lead-planner-u24, 2026-12-27: `headless_cli end` still refused the worktree of the #1446 worker over files that ordinary test runs leave.

## Scope
The test-output rules of `end`, their tests and the guide paragraph.

## Out of Scope
The tests that leave the files; run folders with a name someone chose; anything not named here still refuses.

## Acceptance Criteria
1. The reported names no longer refuse: the asset store's lock file, `data/runs/fieldparity_0`, `_150`, `_600`, `data/runs/replay_hashseed_plain_<pid>` and the status files in `data/runs/workers` (test).
2. Neighbouring names still refuse: another file in `data/runs/workers`, another `fieldparity_` or `replay_hashseed_` name, another file beside the lock (test).
3. The made-up names still refuse when they are older than the worker's first run or cited (test for the citation).

## Related Tickets
TCK-20261227-A-WORKERS-WORKTREE-GOES-WITH-ITS-TEST-OUTPUT

## Related Docs
docs/guides/cross_session_messages.md

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
tools/sessions/

## Assumptions / Open Questions
None open.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
tools/sessions/headless_end_output.py:18 listed the output seen on u24 only. The tests ubuntu's worker ran also leave a lock file, three fixed run folders, a replay run and worker status files, so its worktree could not be removed.

## Approach
Each name was traced to the code that writes it. The three `fieldparity_` folders belong to one test that always writes the same names, so they join the fixed list and a text naming them does not block (two old cleanup lists do name them). The replay run and the worker status files have made-up names and keep the age and citation checks. The lock file holds only its last holder's pid and command.

## Revert Path
Revert the commit; `end` then refuses these names again and removes nothing.

## Implementation Notes
Written by the planner by hand. `data/runs/workers` is judged file by file, and only a made-up `worker-` or `live-worker-` name passes.

## Test Summary
Light script, the tools and static test files that name the worker commands, limits or guide: 388 passed. Code health check OK. Known gap: not run against the real worktree on ubuntu, where the reported names are the only evidence; the names inside its `data/runs/workers` were not in the report.

## Files Changed
- `tools/sessions/headless_end_output.py`
- `tests/tools/test_session_headless_end.py`
- `docs/guides/cross_session_messages.md`

## Completion Summary
`end` accepts four more kinds of test output by exact name; everything else still refuses.
