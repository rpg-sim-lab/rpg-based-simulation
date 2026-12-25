---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261224-SECOND-LIVE-HOLDER-TEST-FAILS-WHEN-THE-CHILD-HAS-NO-COMMAND-LINE-YET
phase: done
date: 2026-12-24
tags: []
---

# TCK-20261224-SECOND-LIVE-HOLDER-TEST-FAILS-WHEN-THE-CHILD-HAS-NO-COMMAND-LINE-YET

## Title
The second-live-holder test sometimes fails, because it reads the child process before its command line is there

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P3

## Route
R1

## Estimate
files 1; src 0; layers 1

## Request Summary
`tests/tools/test_session_resolve_and_hook.py::test_a_second_live_holder_is_flagged` failed once in eight local runs on 2026-12-24 (agent-working-planner, while testing PR #1273, which does not touch this code), then passed.

Cause, measured: `state.process_identity()` right after `subprocess.Popen(["sleep", "30"])` returned an empty `cmdline` in 3 of 400 tries and `sleep 30` 3 ms later. The test records the empty one, so the later liveness check sees another process and prints no warning.

## Scope
In the test, wait until the child's `cmdline` is filled before recording its identity. Give the other tests that start a child and record its identity the same helper.

## Out of Scope
`tools/sessions/state.py`: a real session is recorded long after its start.

## Acceptance Criteria
1. The identity is recorded only once `cmdline` is not empty, with a bounded wait that fails with a clear message.
2. 400 repeats of start, record and liveness check all read live.

## Related Tickets
TCK-20261006-SESSION-START-CLEAR-FALSE-LIVE-HOLDER-WARNING

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
tests/tools/test_session_resolve_and_hook.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None.

## Problem
A rare red in the tools lane that has nothing to do with the PR it appears on: `tests/tools/test_session_resolve_and_hook.py:306` (592c1c613) reads the identity right after `Popen`.

## Approach
Wait for the condition instead of assuming it.

## Revert Path
Revert the commit.

## Implementation Notes
- `start_sleeper()` in a new support file waits, at most 5 s, until `/proc` shows the child's command line, and fails naming the pid otherwise, after it has killed the child.
- Used by every test of `test_session_resolve_and_hook.py` that records a child's identity, by the `child` fixture of `test_session_state.py` and by `_orphan()` of `test_session_launch.py`, which had the same gap (the last one found in review, #1342).
- `test_session_headless_runs.py` already waits for its child. A search of all of `tests/` finds no other test that records a started child's identity: the rest record their own process, a made-up one, or none.

## Test Summary
`test_session_state.py`, `test_session_resolve_and_hook.py` and `test_session_launch.py`: 175 passed, two of them new (a late command line is waited for; one that never shows fails and leaves no child).
400 repeats of start, record and liveness check, run twice: plain `Popen` gave 4 and 3 not live, `start_sleeper()` gave 0 and 0.

## Files Changed
- tests/tools/child_process_support.py
- tests/tools/test_session_resolve_and_hook.py
- tests/tools/test_session_state.py
- tests/tools/test_session_launch.py

## Completion Summary
The tests record a child's identity only once it is complete, so the rare red is gone.
