---
status: historical
layer: guidelines
authority: P1
audience: agent
ticket_id: TCK-20261222-LAUNCH-LOW-DISK-WARNING-WALKS-EVERY-WORKTREE
phase: done
date: 2026-12-22
tags: []
---

# TCK-20261222-LAUNCH-LOW-DISK-WARNING-WALKS-EVERY-WORKTREE

## Title
A seat launch with low free disk starts in seconds: the warning no longer sizes every worktree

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
files 3; src 0; layers 1

## Request Summary
Found by agent-working-planner-u24 on 2026-12-22 while checking the launch of agent-working-implementer-u24-2. With 7.7 GB free (threshold 10 GB), `launch.py --dry-run` took about 15 minutes on a busy disk. With `SESSION_DISK_THRESHOLD_GB=1` the same dry-run took 0.4 s.

## Scope
1. `tools/sessions/disk_headroom.py`: give the warning path a measurement that sizes only `RUN_DATA_DIRS` of each worktree. The warning line uses nothing else.
2. `tools/sessions/launch.py` `disk_warning`: use it, with a time limit; on expiry print the cheap `low_space_line`.
3. Tests: with low free space the launch path never sizes a whole worktree; the warning text is unchanged; expiry falls back to the cheap line.

## Out of Scope
The full report of `disk_headroom.py` run by hand. The threshold value. Freeing disk space.

## Acceptance Criteria
- [x] AC1: a test shows `disk_warning` calls no whole-worktree sizing when free space is low.
- [x] AC2: the warning still names the largest run-data holders.
- [x] AC3: a launch dry-run on the host with low free space is timed and recorded in the ticket.

## Related Tickets
- TCK-20261222-AGENT-WORKING-IMPLEMENTER-U24-TWO-SESSIONS (the launch that showed it).

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
tools/sessions/disk_headroom.py; tools/sessions/launch.py; tests/tools/.

## Assumptions / Open Questions
Other callers of `warning_line` (the session hooks) should be checked for the same walk.

## Durable state, lifecycle and clocks
None: a printed warning.

## Problem
tools/sessions/launch.py:428 (`disk_warning`, at the pre-fix head) calls `disk_headroom.measure`, which sums `dir_bytes(wt)` for every worktree, while `warning_line` prints only run-data sizes.

## Approach
Measure only the run-data folders on the warning path, bounded in time.

## Revert Path
Revert the commit.

## Implementation Notes
`disk_headroom.measure_run_data(root, deadline)` sizes only `RUN_DATA_DIRS`; `dir_bytes` takes an optional deadline. `launch.disk_warning` uses it with a 10 s limit (`WARNING_TIME_LIMIT_S`) and prints the plain line past it. The only other low-space caller, the SessionStart hook, already printed `low_space_line` with no walk; the hand-run report is unchanged.

AC3, u24, 2026-12-22: 55 worktrees, 11.4 GB free, `SESSION_DISK_THRESHOLD_GB=100` to force the low-space path (free space was just above the real 10 GB threshold). `launch.main([... '--dry-run'])` took 0.39 s with an empty temporary state root, so no seat record refused the launch; the line named the run-data holders. The disk was not at the busy state of the original 15-minute case.

## Test Summary
`rpg_light.sh` run of `test_disk_headroom.py`, `test_disk_warning.py`, `test_session_resolve_and_hook.py`, `test_session_launch.py`: 173 passed. `ruff check` findings on the two source files are the same count as before the change.

## Files Changed
- `tools/sessions/disk_headroom.py`
- `tools/sessions/launch.py`
- `tests/tools/test_disk_headroom.py`

## Completion Summary
The low-disk launch warning no longer sizes whole worktrees, and is bounded to 10 s.
