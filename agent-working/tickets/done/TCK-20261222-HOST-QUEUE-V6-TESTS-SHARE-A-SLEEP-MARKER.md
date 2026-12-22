---
status: historical
layer: testing
authority: P1
audience: agent
ticket_id: TCK-20261222-HOST-QUEUE-V6-TESTS-SHARE-A-SLEEP-MARKER
phase: done
date: 2026-12-22
tags: [delivery, escaped-defect]
---

# TCK-20261222-HOST-QUEUE-V6-TESTS-SHARE-A-SLEEP-MARKER

## Title
Host queue v6 tests: parallel cases look for the same sleep process, so main goes red

## Status
DONE

## Tier
hotfix

## Type
bug

## Priority
P0

## Route
R0

## Estimate
files 1; src 0; layers 0

## Request Summary
Reported 2026-12-22 by rpg-planner-ubuntu: `tests/tools/test_host_queue_v6.py::test_a_scope_the_kit_opens_is_ended_with_the_job[cancel]` fails on main af7c1cf46 (run 51049816739, job "Tools · f–z") and on PR #1226. It landed with #1208.

## Scope
`tests/tools/test_host_queue_v6.py` only: each test case that greps for a leftover sleep uses a marker no other case, worker or session shares (for example a duration that includes the pytest worker's pid).

## Out of Scope
The queue scripts, the CI workflow, skips, retries, and any loosening of the "no process is left" assertion.

## Acceptance Criteria
1. Cause shown, not assumed: with an unrelated `sleep 3063` running, the [cancel] case fails before the change and passes after it.
2. The other candidate cause is checked: [cancel] alone, repeated 20 times with no other sleep, has 0 failures. If it fails, stop and report: the runner may leave a process behind.
3. All four leftover-process checks (3061, 3062, 3063, 3064) use an unshared marker.
4. The whole file passes with `-n 4 --dist loadgroup`, collected = ran.

## Related Tickets
TCK-20261222-SEAT-COMMS-HOST-QUEUE-V6-LANE-CANCEL-TIMEOUT

## Related Docs
docs/guides/host_queue.md

## Related Stored Artifacts
None.

## Related Code Areas
tests/tools/test_host_queue_v6.py

## Assumptions / Open Questions
None.

## Durable state, lifecycle and clocks
None.

## Problem
The [cancel] and [timeout] cases both start `sleep 3063`, and the foreground test's two cases both start `sleep 3064`. CI runs the file with `-n auto --dist loadgroup` and no group, so one case's `pgrep -f` can find the other case's live sleep. Inspected in the source; not yet reproduced.
At af7c1cf46: tests/tools/test_host_queue_v6.py:451 and :463 (scope case), :490 and :502 (foreground case).
Failure class: test isolation (shared process name under parallel workers).

## Approach
Give every case its own marker and keep the assertion as strict as it is.

## Revert Path
Revert the one commit; tests only.

## Implementation Notes
Two helpers in the test file: `_sleep_marker` (seconds, the worker pid zero-padded, a case digit) and `_sleeps_left` (the same pgrep, the marker escaped). The assertion is unchanged: no live `sleep <marker>`.

## Test Summary
All through rpg_light.sh, 2026-12-22.
- Before the change, with an unrelated `sleep 3063` running, [cancel] failed on the pgrep assert; after it, the same run passed.
- Before the change, [cancel] alone 20 times with no other sleep: 20 passed, 0 failed.
- After: test_host_queue_v6.py and test_agent_working_paths_guard.py serial: 52 passed, none skipped, both scope cases ran; no `sleep 306*` left.
- AC4 (`-n 4 --dist loadgroup`) is not yet passed: rpg_light.sh refuses `-n` and `--dist`. The parallel proof is this PR's "Tools · f–z" run, and the merge waits for that run (agent-working-planner-u24, 2026-12-22).

## Files Changed
- tests/tools/test_host_queue_v6.py

## Completion Summary
Cause shown: two parallel cases used one `sleep` duration, so one saw the other's live process. Each of the four checks now has its own. AC1 to AC3 met; AC4 waits on the PR's CI run.
