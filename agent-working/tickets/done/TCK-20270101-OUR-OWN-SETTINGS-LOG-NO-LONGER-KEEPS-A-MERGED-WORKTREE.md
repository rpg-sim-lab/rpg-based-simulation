---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20270101-OUR-OWN-SETTINGS-LOG-NO-LONGER-KEEPS-A-MERGED-WORKTREE
phase: done
date: 2027-01-01
tags: [ai, observability]
---

# TCK-20270101-OUR-OWN-SETTINGS-LOG-NO-LONGER-KEEPS-A-MERGED-WORKTREE

## Title
Our own settings log no longer keeps a merged worktree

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
files 5; src 0; layers 1

## Request Summary
Found by rpg-planner-ubuntu, passed on by lead-planner-u24: `headless_cli end` refused a merged, clean worker worktree because of
`tmp/config_change.log`, which our own hook writes. Both hosts have many such worktrees, and disk space is short.

## Scope
The list of known output that both removal checks share, and the place where the hook writes its log.

## Out of Scope
Every other ignored file still keeps the worktree. Nothing is removed by this change itself.

## Acceptance Criteria
1. A merged, clean worktree with this one file can be removed by `headless_cli end` and counts as removable for `prune_branches --worktrees`; any other file under `tmp/` still keeps it.
2. New log lines go to one file in the state folder that all worktrees share, so the trace outlives its worktree.
3. A failure to write the log still costs neither the notification nor the session.

## Related Tickets
TCK-20261031-SDLC-GUARD-PAYLOADS-AND-SECRET-REDACTION (the hook)

## Related Docs
docs/guides/cross_session_messages.md

## Related Stored Artifacts
None.

## Related Code Areas
tools/sessions/headless_end_output.py, tools/sessions/config_change_warning.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
`tools/sessions/headless_end_output.py:75` did not know the file that `tools/sessions/config_change_warning.py:39` writes into every
worktree whose settings change under a running session.

## Approach
Name exactly this file as known output, and write new lines outside the worktree.

## Revert Path
Revert the commit; such worktrees are kept again.

## Implementation Notes
The lines already in a merged worktree go with it. They say when a settings or skill file changed under a session; no tool reads them, and a
committed change is in git.

Added the same evening, found by rpg-planner-ubuntu:
- two outputs of our own tests, `tests/scratch/campaign_reports/` and `tests/scratch/certification_report_test.json`, kept merged worktrees too and
  are on the list now; any other file under `tests/scratch/` still keeps one;
- two tests in `test_session_record_seat.py` failed on both computers because a finished worker's folder holds a link that points at nothing;
  they read links as links now. They also failed whenever a worker was running, because its log grew between the two looks; they leave out the
  two folders that running programs write to and that the checked tool never touches.

## Test Summary
The test files of both removal checks, of the hook and of the settings baseline: 119 passed, 1 skipped. One run of the hook wrote to the shared file.

## Files Changed
tools/sessions/headless_end_output.py, tools/sessions/config_change_warning.py, tests/tools/test_config_change_warning.py,
tests/tools/test_prune_merged_worktrees.py, tests/tools/test_session_headless_end.py, tests/tools/test_session_record_seat.py

## Completion Summary
A merged, clean worktree is no longer kept by our own log file, and the log is in one place.
