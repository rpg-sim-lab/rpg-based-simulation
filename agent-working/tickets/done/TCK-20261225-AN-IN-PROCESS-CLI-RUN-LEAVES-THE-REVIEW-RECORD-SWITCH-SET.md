---
status: historical
layer: testing
authority: P2
audience: agent
ticket_id: TCK-20261225-AN-IN-PROCESS-CLI-RUN-LEAVES-THE-REVIEW-RECORD-SWITCH-SET
phase: done
date: 2026-12-25
tags: []
---

# TCK-20261225-AN-IN-PROCESS-CLI-RUN-LEAVES-THE-REVIEW-RECORD-SWITCH-SET

## Title
An in-process CLI run leaves `OBS_REVIEW_RECORD` set and four import tests fail after it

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
files 2; src small; layers 1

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
A test's result depends on which tests ran before it (src/cli/entry.py:203 on main 1937b1fd5).

## Approach
Restore the environment.

## Revert Path
Revert the PR.

## Implementation Notes
Both sides fixed. `--review-record` now sets `OBS_REVIEW_RECORD` only while the `cli` or `serve` command runs and puts the old value back, also after an error. It stays an environment variable: handing it down as a setting would change how the kernel builds its records. It was the only environment variable `src/cli` writes.
The leaking test was `test_the_review_record_flag_switches_the_record_on_for_the_process`: `monkeypatch.delenv(..., raising=False)` on an unset name records nothing, and the later `delenv` of the value the code had set made the teardown restore "1".

## Test Summary
The old flag test followed by the off-mode import test: the 4 cases fail. After the change, the whole review record test file followed by the whole architecture file: 46 passed. The flag test now runs `entry.main()` for both commands, with and without the flag, a prior value or none, and an error.

## Files Changed
src/cli/entry.py, tests/unit/observability/test_review_record.py, docs/observability/review_record.md

## Completion Summary
A command line run no longer leaves the review record switch set.
