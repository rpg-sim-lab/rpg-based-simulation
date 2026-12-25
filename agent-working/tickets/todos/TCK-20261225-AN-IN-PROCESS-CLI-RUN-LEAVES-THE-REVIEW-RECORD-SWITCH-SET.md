---
status: active
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261225-AN-IN-PROCESS-CLI-RUN-LEAVES-THE-REVIEW-RECORD-SWITCH-SET
phase: open
date: 2026-12-25
tags: []
---

# TCK-20261225-AN-IN-PROCESS-CLI-RUN-LEAVES-THE-REVIEW-RECORD-SWITCH-SET

## Title
An in-process CLI run leaves `OBS_REVIEW_RECORD` set and four import tests fail after it

## Status
OPEN

## Tier
hotfix

## Type
bug

## Priority
P3

## Request Summary
`src/cli/entry.py` writes `os.environ["OBS_REVIEW_RECORD"] = "1"` and does not restore it. A test that runs the CLI in-process therefore changes later tests. With the variable set, four cases of `test_unguarded_import_in_scratch_kernel_is_caught` in `tests/architecture/test_off_mode_imports_no_heavy_observability.py` fail; without it the file passes 7 of 7. Seen on main ba74d3e42 (file run with the variable set) and in a combined pytest run on the event_shapers split branch. Which earlier test leaves it set is not identified.

## Scope
Make `src/cli/entry.py` restore the variable after the run. Testing may instead, or also, clean up on the test side. Say which.

## Out of Scope
What the review record switch does.

## Acceptance Criteria
1. The four cases pass in a run where the leaking test runs first.

## Related Tickets
TCK-20261117-SPLIT-EVENT-SHAPERS-BELOW-ITS-LINE-CEILINGS (where it was seen)

## Related Docs
None.

## Related Stored Artifacts
None.

## Related Code Areas
src/cli/entry.py, tests/architecture/test_off_mode_imports_no_heavy_observability.py

## Assumptions / Open Questions
Owner: rpg-planner-ubuntu (the real fix is in `src/`, which routes to RPG, and its lane built the review record). Testing's option: a test-side clean-up that clears the variable (testing-planner agrees with the finding).

## Durable state, lifecycle and clocks
None.

## Problem
A test's result depends on which tests ran before it.

## Approach
Restore the environment.

## Revert Path
Revert the PR.

## Implementation Notes

## Test Summary

## Files Changed

## Completion Summary
