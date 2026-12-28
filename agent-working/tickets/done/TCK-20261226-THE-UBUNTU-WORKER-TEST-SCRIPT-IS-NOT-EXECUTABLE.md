---
status: historical
layer: ai
authority: P1
audience: agent
ticket_id: TCK-20261226-THE-UBUNTU-WORKER-TEST-SCRIPT-IS-NOT-EXECUTABLE
phase: done
date: 2026-12-26
tags: [process-improvement, agent-monitoring]
---

# TCK-20261226-THE-UBUNTU-WORKER-TEST-SCRIPT-IS-NOT-EXECUTABLE

## Title
A worker on ubuntu can start its test script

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
Found by rpg-planner-ubuntu while preparing the confined worker run on ubuntu, relayed by both host leads: `tools/sessions/worker_tests.sh` has mode 100644 on main.

## Scope
1. Set the script's mode to 100755.
2. Its tests call it by its path, as a worker does, not through `bash`.
3. A test that every repository script named in a host's check rules is executable.

## Out of Scope
`worker_check_kit.sh`: only its installed copy is called, and that copy is executable.

## Acceptance Criteria
1. The script starts when called by its path.
2. Removing the mode bit makes a test fail.

## Related Tickets
TCK-20261226-WORKER-CHECKS-IN-ANY-FOLDER-AND-A-FIX-RUN-ON-A-CLOSED-TICKET

## Related Docs
docs/guides/cross_session_messages.md (Headless workers)

## Related Stored Artifacts
None (hotfix).

## Related Code Areas
tools/sessions/, registries/headless/limits.yaml, tests/tools/

## Assumptions / Open Questions
None open.

## Durable state, lifecycle and clocks
N/A: no src change.

## Problem
The only test form a worker on ubuntu may use (registries/headless/limits.yaml:46) fails with "Permission denied" (rc 126), so its tests cannot run. The existing tests started the script through `bash`, which needs no mode bit, and so passed.

## Approach
Set the mode bit, call the script by its path in its tests, and check the mode of every repository script the check rules name.

## Revert Path
Revert the commit.

## Implementation Notes
The new test reads the check rules of all hosts from the working tree, so a script added there later is covered too.

## Test Summary
Light script on u24, `test_worker_check_kit.py` and `test_session_headless_runs.py`: 12 failed and 87 passed with the old mode, 99 passed with the new one. Not run on ubuntu; the confined worker run there does that after the merge.

## Files Changed
- `tools/sessions/worker_tests.sh` (mode only)
- `tests/tools/test_worker_check_kit.py`, `tests/tools/test_session_headless_runs.py`

## Completion Summary
The ubuntu test script is executable, and a test fails if it or another named repository script loses the mode bit.
