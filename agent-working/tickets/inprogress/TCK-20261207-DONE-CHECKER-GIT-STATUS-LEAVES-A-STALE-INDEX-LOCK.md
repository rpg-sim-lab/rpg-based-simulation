---
status: active
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261207-DONE-CHECKER-GIT-STATUS-LEAVES-A-STALE-INDEX-LOCK
phase: open
date: 2026-12-07
tags: [delivery, process-improvement]
---

# TCK-20261207-DONE-CHECKER-GIT-STATUS-LEAVES-A-STALE-INDEX-LOCK

## Title
done_checker's git status stops leaving a stale index.lock when it times out

## Status
INPROGRESS

## Tier
hotfix

## Type
bug

## Priority
P2

## Route
R1

## Estimate
files 8; src 0; layers 1

## Request Summary
Finding from rpg-planner (2026-12-07). The lead asked that a ticket exist. Lane B's worktree git dir `.git/worktrees/three-view-review/` held a 0-byte `index.lock`. Its mtime was 15:17:39 +07, one second after the closure step's .out and during `done_checker_static.py`'s run, whose .out ends at 15:18:06. No git process held it. It blocked `git add`, and removing it needed the owner's yes (#1045 7476519434). Suspected cause (inspected, not reproduced): `done_checker_static.py` about l.618-628 runs `git status --porcelain` with `timeout=10`. `git status` takes `index.lock` to refresh the index, and `subprocess.run`'s timeout kills git mid-refresh, leaving the lock behind. The worktree is on a large repo with a slow disk.

## Scope
- Run that call as `git --no-optional-locks status --porcelain`. It never takes the lock, and tools/registry_cache.py uses the same form.
- Check every other `subprocess` git call under tools/gate_checks/ and tools/agent-monitoring/ for a lock-taking command (status, diff without --no-index, add, commit). Apply the same flag to read-only ones, and list them in the ticket.
- Keep the fail-open behaviour (a timeout still returns an empty set).

## Out of Scope
- Raising the timeout alone. That shortens the window but still leaves a lock on kill.
- Removing existing stale locks. Each removal is an owner delete.

## Acceptance Criteria
1. The done_checker `git status` call carries `--no-optional-locks`. A test pins the argv.
2. A test with a stubbed `subprocess.run` that raises `TimeoutExpired` shows the fail-open result is unchanged.
3. The audit list of other git calls is in Implementation Notes, each marked changed or already safe.

## Related Tickets
- TCK-20261206-DOCS-REGISTRY-STOPS-CONFLICTING-BETWEEN-PRS (registry_cache already uses --no-optional-locks)

## Related Docs
- docs/guides/delivery_process.md

## Related Stored Artifacts
None.

## Related Code Areas
- tools/gate_checks/done_checker_static.py
- tests/tools/test_done_checker_static.py

## Assumptions / Open Questions
- Not reproduced. The cause is inferred from the mtime and the timeout path; the fix is safe either way, since read-only status has no need for the lock.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
A timed-out `git status` inside the done checker can leave `index.lock` behind, which blocks the next `git add` until someone deletes it.

## Approach
Use `--no-optional-locks` on read-only git calls in the close tools.

## Revert Path
Revert the PR; the call takes the optional lock again.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
